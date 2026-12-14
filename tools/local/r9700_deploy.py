"""Assemble a relocatable Windows R9700 runtime from verified local build assets."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from portable_presets import set_flag, write_presets
from portable_cuda import stage_cuda, update_manifest
from portable_models import stage_models, validate_models

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / '.strata-local'
TEMPLATES = Path(__file__).parent / 'portable'
MODEL_SOURCE = ROOT / 'deploy/models/qwen4-gsq'
CONFIG_SOURCE = ROOT / 'deploy/configs/gsq.json'
PYTHON_SOURCE = ROOT / 'deploy/runtime/python'


def copy_file(source: Path, destination: Path) -> None:
    source, destination = Path(source), Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and (destination.stat().st_size, destination.stat().st_mtime_ns) == (source.stat().st_size, source.stat().st_mtime_ns):
        return
    print(f'Copying {destination.name}', flush=True)
    shutil.copy2(source, destination)


def copy_tree(source: Path, destination: Path, ignore=None) -> None:
    if source.resolve() == destination.resolve():
        return
    shutil.copytree(source, destination, dirs_exist_ok=True, copy_function=copy_file, ignore=ignore)


def stage_hip(output: Path) -> None:
    """Keep the engine staging tree only for the duration of this build."""
    rocm = (LOCAL / 'rocm-root.txt').read_text(encoding='utf-8').strip()
    with tempfile.TemporaryDirectory(prefix='hip-package-', dir=LOCAL) as temporary:
        subprocess.run([
            sys.executable, '-B', str(ROOT / 'terminal/tools/hip/package_windows.py'),
            '--build', str(LOCAL / 'build-fork-hip102'), '--rocm', rocm,
            '--archs', 'gfx1201', '--rocm-version', '10.2.0a20260930',
            '--vision-cpu', str(LOCAL / 'build-fork-vision/bin/strata-vision.exe'),
            '--out', temporary, '--no-archive',
        ], check=True)
        copy_tree(Path(temporary) / 'strata-windows-x64-hip', output / 'bin')


def stage_uv(output: Path, uv: Path) -> None:
    copy_file(uv, output / 'bin/uv.exe')
    copy_file(ROOT / 'tools/packaging/locks/runtime-windows-x86_64-cp312.txt',
              output / 'runtime/requirements.lock')
    for name in ('LICENSE-MIT', 'LICENSE-APACHE'):
        copy_file(TEMPLATES / 'uv' / name, output / 'bin/licenses/uv' / name)
    env = {**os.environ, 'UV_CACHE_DIR': str(LOCAL / 'uv-cache'),
           'PYTHONNOUSERSITE': '1', 'PYTHONDONTWRITEBYTECODE': '1'}
    for key in ('PYTHONHOME', 'PYTHONPATH', 'VIRTUAL_ENV'):
        env.pop(key, None)
    subprocess.run([str(output / 'bin/uv.exe'), 'pip', 'sync', '--offline', '--no-config',
                    '--no-python-downloads', '--python', str(output / 'runtime/python/python.exe'),
                    '--require-hashes', '--only-binary', ':all:', '--strict',
                    str(output / 'runtime/requirements.lock')], check=True, env=env)


def write_manifest(output: Path, commit: str) -> None:
    print('Hashing the runtime files...', flush=True)
    files = []
    for path in sorted(output.rglob('*')):
        relative = path.relative_to(output)
        if (relative.parts[0] == 'state' or '__pycache__' in relative.parts or
                path.suffix == '.pyc' or path == output / 'manifest.json'):
            continue
        if path.is_file():
            with path.open('rb') as stream:
                digest = hashlib.file_digest(stream, 'sha256').hexdigest()
            files.append({'path': relative.as_posix(), 'bytes': path.stat().st_size, 'sha256': digest})
    manifest = {'schema_version': 1, 'source_commit': commit,
                'source_patch': 'Windows macro collision: far renamed to far_chunks in generate.cpp',
                'platform': 'windows-x64', 'gpu': 'gfx1201', 'files': files}
    if (output / 'bin/cuda/BUILD.json').is_file():
        manifest.update(backends=['hip', 'cuda'], cuda_build='bin/cuda/BUILD.json')
    (output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print(f'Ready: {output} ({sum(f["bytes"] for f in files) / 2**30:.2f} GiB)', flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT / 'deploy')
    parser.add_argument('--uv', type=Path, help='uv executable to include; defaults to uv on PATH')
    parser.add_argument('--cuda-build', type=Path, help='include this CUDA q4_lite build in a new bundle')
    parser.add_argument('--add-cuda', action='store_true', help='add CUDA to an existing bundle without rebuilding its Radeon payload')
    parser.add_argument('--refresh-manifest', action='store_true', help='rehash an existing stopped bundle after intentional changes')
    args = parser.parse_args()
    output = args.out.resolve()
    if output == ROOT or not output.is_relative_to(ROOT):
        raise SystemExit('The staging folder must be a child of this checkout.')
    if args.add_cuda:
        if args.refresh_manifest:
            raise SystemExit('--add-cuda and --refresh-manifest are separate operations.')
        if not (output / 'manifest.json').is_file():
            raise SystemExit('--add-cuda requires an existing portable bundle.')
        changed = stage_cuda(output, (args.cuda_build or LOCAL / 'build-fork-cuda').resolve())
        for source, destination in ((TEMPLATES / 'portable.py', output / 'runtime/portable.py'),
                                    (TEMPLATES / 'README.txt', output / 'README.txt')):
            copy_file(source, destination)
            changed.append(destination)
        update_manifest(output, changed)
        print(f'CUDA added to {output}. Use START-CUDA.bat; NVIDIA inference is not validated on this host.')
        return 0
    if args.refresh_manifest:
        status = subprocess.run([str(output / 'bin/uv.exe'), 'run', '--offline', '--no-config',
                                 '--no-project', '--no-env-file', '--no-python-downloads',
                                 '--cache-dir', str(LOCAL / 'uv-cache'),
                                 '--python', str(output / 'runtime/python/python.exe'), 'python', '-B',
                                 str(output / 'runtime/portable.py'), 'status', '--json'],
                                check=True, capture_output=True, text=True)
        if json.loads(status.stdout).get('state') != 'stopped':
            raise SystemExit('Stop this bundle before refreshing its manifest.')
        write_manifest(output, (output / 'runtime/app/COMMIT').read_text(encoding='utf-8').strip())
        return 0
    if (output / 'state').exists():
        raise SystemExit('Refusing to overwrite a used runtime folder. Stage to a fresh folder instead.')
    validate_models(MODEL_SOURCE)
    cfg = json.loads(CONFIG_SOURCE.read_text(encoding='utf-8'))
    uv = shutil.which(str(args.uv or 'uv')) or args.uv
    if not uv or not Path(uv).is_file():
        raise SystemExit('uv is required to assemble the runtime. Put uv on PATH or pass --uv PATH.')
    if not (PYTHON_SOURCE / 'python.exe').is_file():
        raise SystemExit('The private Python runtime is required in deploy/runtime/python.')
    stage_hip(output)

    spec = importlib.util.spec_from_file_location('terminal_packaging', ROOT / 'tools/packaging/package_terminal.py')
    packaging = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(packaging)
    app = output / 'runtime/app'
    for item in packaging.PAYLOAD:
        source = packaging.source_of(item)
        if source.is_dir():
            copy_tree(source, app / item, packaging.ignore)
        else:
            copy_file(source, app / item)
    for item in packaging.TOOLS_SUBSET:
        copy_file(ROOT / 'terminal/tools' / item, app / 'tools' / item)
    (app / 'VERSION').write_text(packaging._source_version() + '\n', encoding='utf-8')
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    (app / 'COMMIT').write_text(commit + '\n', encoding='utf-8')
    copy_tree(PYTHON_SOURCE, output / 'runtime/python', shutil.ignore_patterns('__pycache__', '*.pyc'))
    stage_uv(output, Path(uv).resolve())
    copy_file(TEMPLATES / 'portable.py', output / 'runtime/portable.py')

    stage_models(MODEL_SOURCE, output / 'models/qwen4-gsq')
    set_flag(cfg, '--ple-io', 'direct')
    write_presets(output, cfg)
    for name in ('README.txt', 'DOWNLOADS.md'):
        copy_file(TEMPLATES / name, output / name)
    for name in ('LICENSE', 'NOTICE'):
        if (ROOT / name).is_file():
            copy_file(ROOT / name, output / name)
    if args.cuda_build:
        stage_cuda(output, args.cuda_build.resolve())
    write_manifest(output, commit)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
