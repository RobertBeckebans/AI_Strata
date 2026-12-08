"""Stage a locally built CUDA engine beside the shared portable payload."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from portable_presets import write_cuda_presets


def stage_cuda(output: Path, build: Path) -> list[Path]:
    cache = {}
    for line in (build / 'CMakeCache.txt').read_text(encoding='utf-8').splitlines():
        if line.startswith(('#', '//')) or '=' not in line or ':' not in line:
            continue
        key, value = line.split('=', 1)
        cache[key.split(':', 1)[0]] = value
    if (cache.get('STRATA_ENABLE_CUDA') != 'ON' or cache.get('STRATA_ENABLE_HIP') != 'OFF'
            or cache.get('STRATA_GEOMETRY') != 'q4_lite'):
        raise ValueError('Use a CUDA-only q4_lite build (BUILD-STRATA-CUDA.cmd).')
    toolkit = Path(cache['CMAKE_CUDA_COMPILER']).parent.parent
    destination = output / 'bin/cuda'
    sources = [(build / name, destination / name) for name in ('strata.exe', 'strata-device.exe')]
    for pattern in ('cudart64_*.dll', 'cublas64_*.dll', 'cublasLt64_*.dll'):
        matches = [p for folder in (toolkit / 'bin/x64', toolkit / 'bin') for p in folder.glob(pattern)]
        if len(matches) != 1:
            raise ValueError(f'Expected one {pattern} in {toolkit}, found {len(matches)}')
        sources.append((matches[0], destination / matches[0].name))
    sources.append((toolkit / 'EULA.txt', destination / 'licenses/NVIDIA-CUDA-EULA.txt'))
    # Keep the existing MSVC redistributables available beside either engine.
    sources.extend((p, destination / p.name) for p in (output / 'bin').glob('*.dll')
                   if p.name.startswith(('msvcp', 'vcruntime')))
    for source, _ in sources:
        if not source.is_file():
            raise FileNotFoundError(source)
    written = []
    for source, target in sources:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        written.append(target)
    version = subprocess.check_output([str(toolkit / 'bin/nvcc.exe'), '--version'], text=True).strip()
    root = Path(__file__).resolve().parents[2]
    info = {'source': 'local-build', 'backend': 'cuda', 'platform': 'windows-x64',
            'version': cache.get('CMAKE_PROJECT_VERSION', 'unknown'),
            'archs': cache['CMAKE_CUDA_ARCHITECTURES'].split(';'), 'geometry': 'q4_lite',
            'toolkit': version, 'vision': 'cpu', 'lib_dirs': ['.'],
            'source_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip(),
            'gpu_inference_tested': False}
    path = destination / 'BUILD.json'
    path.write_text(json.dumps(info, indent=2) + '\n', encoding='utf-8')
    written.append(path)
    written.extend(write_cuda_presets(output))
    return written


def update_manifest(output: Path, changed: list[Path]) -> None:
    """Hash the files this additive operation wrote; preserve other payload records."""
    path = output / 'manifest.json'
    manifest = json.loads(path.read_text(encoding='utf-8'))
    entries = {item['path']: item for item in manifest['files']}
    for file in changed:
        relative = file.relative_to(output).as_posix()
        with file.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        entries[relative] = {'path': relative, 'bytes': file.stat().st_size, 'sha256': digest}
    manifest['files'] = sorted(entries.values(), key=lambda item: item['path'])
    manifest['backends'] = ['hip', 'cuda']
    manifest['cuda_build'] = 'bin/cuda/BUILD.json'
    temporary = path.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    temporary.replace(path)
