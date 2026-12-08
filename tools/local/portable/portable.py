"""Run the bundled GSQ server without a checkout, SDK or system Python."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'runtime/app'
LOCATION = hashlib.sha256(str(ROOT).casefold().encode()).hexdigest()[:12]
STATE = ROOT / 'state' / LOCATION
PROFILE = 'portable-gsq'
PATH_FLAGS = {'--pack', '--native', '--native-dense-gguf', '--ple-gguf', '--expert-profile', '--mtp'}


def bundle_path(value: str) -> str:
    path = (ROOT / value).resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError(f'Path must stay inside the runtime folder: {value}')
    return str(path)


def configure_environment() -> None:
    for folder in ('tmp', 'profiles', 'runtime', 'appdata', 'cache'):
        (STATE / folder).mkdir(parents=True, exist_ok=True)
    os.environ.update({
        'STRATA_NO_HANDOVER': '1', 'STRATA_NO_PATH': '1',
        'STRATA_PROFILE_DIR': str(STATE / 'profiles'),
        'STRATA_RUNTIME_DIR': str(STATE / 'runtime'),
        'STRATA_COMPONENTS_DIR': str(STATE / 'components'),
        'STRATA_DATA_DIR': str(ROOT / 'models'),
        'STRATA_INSTALL_DIR': str(APP),
        'LOCALAPPDATA': str(STATE / 'appdata'), 'APPDATA': str(STATE / 'appdata'),
        'TEMP': str(STATE / 'tmp'), 'TMP': str(STATE / 'tmp'),
        'XDG_CACHE_HOME': str(STATE / 'cache'), 'HF_HOME': str(STATE / 'cache/huggingface'),
        'PYTHONNOUSERSITE': '1', 'PYTHONDONTWRITEBYTECODE': '1',
    })
    for key in ('PYTHONHOME', 'PYTHONPATH', 'HIP_PATH', 'ROCM_PATH', 'STRATA_HIPBLASLT_TUNING'):
        os.environ.pop(key, None)
    sys.path.insert(0, str(APP))
    # The detached owner process uses this interpreter's module search path.
    os.chdir(APP)


def resolve_config(preset: str = 'gsq') -> dict:
    contexts = ('128k', '256k', '512k', '640k', '768k', '1m')
    allowed = {f'{base}{suffix}' for base in ('gsq', 'gsq-cuda')
               for suffix in ('', *[f'-{label}' for label in contexts],
                               *[f'-16gb-{label}' for label in contexts])}
    if preset not in allowed:
        raise ValueError(f'Unknown preset: {preset}')
    cfg = json.loads((ROOT / 'configs' / f'{preset}.json').read_text(encoding='utf-8'))
    for key in ('exe', 'cwd', 'tokenizer'):
        cfg[key] = bundle_path(cfg[key])
    cfg['lib_dirs'] = [bundle_path(path) for path in cfg['lib_dirs']]
    for key in ('HIP_PATH', 'ROCM_PATH'):
        if key in cfg.get('env', {}):
            cfg['env'][key] = bundle_path(cfg['env'][key])
    for i, arg in enumerate(cfg['args'][:-1]):
        if arg in PATH_FLAGS:
            cfg['args'][i + 1] = bundle_path(cfg['args'][i + 1])
    for key in ('exe', 'mmproj', 'model'):
        cfg['vision'][key] = bundle_path(cfg['vision'][key])
    cfg['log'] = str(STATE / 'engine.log')
    for path in [cfg['exe'], cfg['tokenizer'], *[cfg['vision'][key] for key in ('exe', 'mmproj', 'model')]]:
        if not Path(path).exists():
            raise FileNotFoundError(f'Bundle file is missing: {path}')
    return cfg


def start_config(cfg: dict, profiles, runtime) -> dict:
    current = runtime.status(PROFILE)
    config_path = STATE / 'gsq.json'
    previous = config_path.read_bytes() if config_path.exists() else None
    if current.get('generation_ready') and previous is not None:
        if json.loads(previous) == cfg:
            return current
    elif current.get('state') not in ('stopped', 'stale'):
        raise RuntimeError('This bundle is busy. Wait for startup or use STOP.bat.')
    config_path.write_text(json.dumps(cfg, indent=2) + '\n', encoding='utf-8')
    try:
        if current.get('generation_ready'):
            # A previous failed launch may have restored a private rollback snapshot.
            plan = runtime.plan_restart(PROFILE, allow_source_migration=True, allow_source_switch=True)
            if not plan.get('ok'):
                raise RuntimeError(f'Cannot switch preset: {plan.get("error", "preflight failed")}')
            result = runtime.restart(
                PROFILE, timeout=1000, startup_wait=300, allow_source_migration=True,
                allow_source_switch=True,
                expected_source_sha256=plan['candidate_source_sha256'],
                expected_owner_id=current['owner_id'],
                expected_instance_id=current['instance_id'])
        else:
            if not (STATE / 'profiles' / f'{PROFILE}.json').exists():
                profiles.create(PROFILE, str(config_path))
            result = runtime.start(PROFILE, wait=300)
        if not result.get('ok') or not result.get('generation_ready'):
            if previous is not None:
                config_path.write_bytes(previous)
        return result
    except Exception:
        if previous is not None:
            config_path.write_bytes(previous)
        raise


def verify_files() -> dict:
    manifest = json.loads((ROOT / 'manifest.json').read_text(encoding='utf-8'))
    failed = []
    for entry in manifest['files']:
        path = Path(bundle_path(entry['path']))
        if not path.is_file() or path.stat().st_size != entry['bytes']:
            failed.append(entry['path'])
            continue
        with path.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        if digest != entry['sha256']:
            failed.append(entry['path'])
    return {'ok': not failed, 'checked_files': len(manifest['files']), 'failed': failed}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('start', 'stop', 'status', 'check', 'plan'))
    parser.add_argument('--preset', default='gsq')
    parser.add_argument('--plan', action='store_true', help='show the selected config without starting or stopping a server')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    configure_environment()
    try:
        from strata_control import profiles, runtime
        if args.action == 'plan' or args.plan:
            result = {'ok': True, 'preset': args.preset, 'config': resolve_config(args.preset)}
        elif args.action == 'check':
            result = verify_files()
        elif args.action == 'status':
            result = runtime.status(PROFILE)
        elif args.action == 'stop':
            result = runtime.stop(PROFILE)
        else:
            result = start_config(resolve_config(args.preset), profiles, runtime)
        if args.json:
            print(json.dumps(result, ensure_ascii=True))
        elif args.action == 'start' and result.get('generation_ready'):
            print('GSQ with CPU vision and MTP is ready.')
            print('Profile: ' + args.preset)
            print('Chat: ' + result['api_url'])
            print('The server keeps running after this window closes. Use STOP.bat before moving the folder.')
        else:
            print(json.dumps(result, indent=2, ensure_ascii=True))
        return 0 if result.get('ok', False) else 1
    except Exception as exc:
        print(json.dumps({'ok': False, 'error': str(exc)}) if args.json else f'Error: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    if sys.platform == 'win32':
        sys.modules['_wmi'] = None
    raise SystemExit(main())
