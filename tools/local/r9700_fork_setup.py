"""Use the central deploy/models assets and write an explicit local HIP config.

Run with uv and the private Python in deploy/runtime/python.
No model download, source-weight edits or automatic engine substitution.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from portable_models import MODEL_NAME, validate_models

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / '.strata-local'
MODELS = ROOT / 'deploy/models/qwen4-gsq'
PACK = MODELS / 'pack'
TRUNK = MODELS / MODEL_NAME
PROFILE = MODELS / 'expert-profile.bin'
MTP = MODELS / 'mtp'

def run(tool, *args):
    subprocess.run([sys.executable, str(ROOT / 'terminal/tools' / tool), *map(str, args)], check=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-gguf', type=Path, help='original GSQ shard, only needed to recreate a missing trunk')
    args = parser.parse_args()
    ple = MODELS / 'Qwen4-35B-A3B-ngram-Q8_0.gguf'
    projector = MODELS / 'Qwen4-35B-A3B-mmproj-F16.gguf'
    for path in (ple, projector, MTP / 'dense.bin', MTP / 'experts.bin'):
        if not path.is_file():
            raise SystemExit(f'Missing required file: {path}')
    MODELS.mkdir(parents=True, exist_ok=True)
    if not TRUNK.is_file():
        if not args.source_gguf or not args.source_gguf.is_file():
            raise SystemExit('Missing prepared trunk. Pass --source-gguf with the original GSQ shard; see DOWNLOADS.md.')
        run('qwen4_split_gguf.py', '--gguf', args.source_gguf, '--out', TRUNK)
    if not (PACK / 'native_experts.txt').is_file():
        run('iq_pack.py', '--gguf', TRUNK, '--out', PACK, '--compat-bf16')
        record_path = PACK / 'compat-bf16.json'
        record = json.loads(record_path.read_text(encoding='utf-8'))
        record['source'] = 'models/qwen4-gsq/' + MODEL_NAME
        record_path.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    if not PROFILE.is_file():
        run('make_profile.py', '--no-base', '--n-layer', 40, '--n-expert', 256, '--out', PROFILE)
    validate_models(MODELS)
    sdk_file = LOCAL / 'rocm-root.txt'
    if not sdk_file.is_file():
        raise SystemExit('Build the fork first: .strata-local/rocm-root.txt is missing.')
    rocm = Path(sdk_file.read_text(encoding='utf-8-sig').strip())
    engine = LOCAL / 'build-fork-hip102/strata.exe'
    vision = LOCAL / 'build-fork-vision/bin/strata-vision.exe'
    for path in (engine, vision):
        if not path.is_file():
            raise SystemExit(f'Build output missing: {path}')
    cfg = {
        'exe': str(engine), 'cwd': str(ROOT / 'terminal'),
        'tokenizer': str(PACK / 'tokenizer'),
        'model_name': 'qwen4-35b-a3b-gsq-rco-iq3_xxs-fork',
        'arch': 'qwen4exp_q4_lite', 'backend': 'hip', 'gpu': 0,
        'lib_dirs': [str(rocm / 'bin')],
        'env': {'HIP_PATH': str(rocm), 'ROCM_PATH': str(rocm), 'HIP_VISIBLE_DEVICES': '0'},
        'host': '127.0.0.1', 'port': 8081, 'parallel': 1,
        'thinking': 'on', 'effort': 'high', 'drafting': 'mtp',
        'open_browser': False, 'log': str(LOCAL / 'fork-gsq.engine.log'),
        'args': ['--pack', str(PACK), '--native', str(TRUNK), '--native-dense-gguf', str(TRUNK),
                 '--ple-gguf', str(ple), '--ple-io', 'direct',
                 '--expert-profile', str(PROFILE), '--expert-cache', 'auto',
                 '--prefill', '4096', '--vram-reserve-mib', '512', '--max-context', '131072',
                 '--kv', 'int8', '--kv-resident', '32768', '--mtp', str(MTP), '--spec', '3', '--spec-min-p', '0.5'],
        'vision': {'exe': str(vision), 'mmproj': str(projector), 'model': str(TRUNK),
                   'gpu': False, 'max_tokens': 1024, 'threads': 16},
    }
    path = LOCAL / 'fork-gsq.json'
    path.write_text(json.dumps(cfg, indent=2) + '\n', encoding='utf-8')
    print(f'Config written: {path}')

if __name__ == '__main__':
    main()
