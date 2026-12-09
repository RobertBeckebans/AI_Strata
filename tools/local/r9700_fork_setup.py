"""Prepare the user's existing GSQ files and write an explicit local HIP config.

Run with the private Python installed in .strata-local/terminal/current/python.
No model download, source-weight edits or automatic engine substitution.
"""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / '.strata-local'
MODELS = ROOT / 'models/qwen4-35b-a3b'
PREP = LOCAL / 'models/qwen4-gsq-fork'
PACK = LOCAL / 'packs/qwen4-gsq-fork'
TRUNK = PREP / 'trunk40.gguf'
PROFILE = PREP / 'expert-profile-40x256.bin'
MTP = LOCAL / 'models/qwen4-35b-a3b/prepared/UD-IQ4_XS/mtp-rt'

def run(tool, *args):
    subprocess.run([sys.executable, str(ROOT / 'terminal/tools' / tool), *map(str, args)], check=True)

def main():
    source = MODELS / 'Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-00001-of-00002.gguf'
    ple = MODELS / 'Qwen4-35B-A3B-ngram-Q8_0.gguf'
    projector = MODELS / 'Qwen4-35B-A3B-mmproj-F16.gguf'
    for path in (source, ple, projector, MTP / 'dense.bin', MTP / 'experts.bin'):
        if not path.is_file():
            raise SystemExit(f'Missing required file: {path}')
    PREP.mkdir(parents=True, exist_ok=True)
    if not TRUNK.is_file():
        run('qwen4_split_gguf.py', '--gguf', source, '--out', TRUNK)
    if not (PACK / 'native_experts.txt').is_file():
        run('iq_pack.py', '--gguf', TRUNK, '--out', PACK, '--compat-bf16')
    if not PROFILE.is_file():
        run('make_profile.py', '--no-base', '--n-layer', 40, '--n-expert', 256, '--out', PROFILE)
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
