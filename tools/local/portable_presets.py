"""Generate relative GSQ configurations and paired Windows/Git Bash starters."""
from __future__ import annotations

import copy
import json
from pathlib import Path

CONTEXTS = {'128k': 131072, '256k': 262144, '512k': 524288,
            '640k': 655360, '768k': 786432, '1m': 1048576}


def set_flag(config: dict, flag: str, value: str) -> None:
    args = config['args']
    if flag in args:
        args[args.index(flag) + 1] = value
    else:
        args.extend((flag, value))


def write_starters(output: Path, name: str, command: str) -> None:
    bat = ('@echo off\nsetlocal EnableExtensions DisableDelayedExpansion\n'
           'set "PYTHONHOME="\nset "PYTHONPATH="\nset "PYTHONNOUSERSITE=1"\n'
           'set "PYTHONDONTWRITEBYTECODE=1"\n'
           'set "VIRTUAL_ENV="\nset "UV_CACHE_DIR=%~dp0state\\uv-cache"\n'
           '"%~dp0bin\\uv.exe" run --offline --no-config --no-project --no-env-file --no-python-downloads '
           f'--python "%~dp0runtime\\python\\python.exe" python -B "%~dp0runtime\\portable.py" {command} %*\n'
           'set "STRATA_RESULT=%errorlevel%"\n'
           'if not "%STRATA_RESULT%"=="0" if "%~1"=="" pause\nexit /b %STRATA_RESULT%\n')
    (output / f'{name}.bat').write_text(bat, encoding='ascii', newline='\r\n')
    shell = ('#!/usr/bin/env bash\nset -euo pipefail\n'
             'ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"\n'
             'case "$(uname -s)" in\n'
             '  MINGW*|MSYS*) ;;\n'
             '  *) echo "This Windows gfx1201 bundle requires Git Bash on Windows; it contains no native Linux engine." >&2; exit 1 ;;\n'
             'esac\n'
             'unset PYTHONHOME PYTHONPATH VIRTUAL_ENV\n'
             'export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1\n'
             'export UV_CACHE_DIR="$ROOT/state/uv-cache"\n'
             'exec "$ROOT/bin/uv.exe" run --offline --no-config --no-project --no-env-file --no-python-downloads '
             f'--python "$ROOT/runtime/python/python.exe" python -B "$ROOT/runtime/portable.py" {command} "$@"\n')
    path = output / f'{name}.sh'
    path.write_text(shell, encoding='ascii', newline='\n')
    path.chmod(0o755)


def write_presets(output: Path, base: dict) -> None:
    (output / 'configs').mkdir(parents=True, exist_ok=True)
    (output / 'configs/gsq.json').write_text(json.dumps(base, indent=2) + '\n', encoding='utf-8')
    for small in (False, True):
        for label, tokens in CONTEXTS.items():
            config = copy.deepcopy(base)
            set_flag(config, '--max-context', str(tokens))
            if small:
                set_flag(config, '--prefill', '1024')
                set_flag(config, '--kv-resident', '20480')
                set_flag(config, '--vram-reserve-mib', '1536')
                set_flag(config, '--conversation-cache-mib', '0')
            variant = '16gb-' if small else ''
            preset = f'gsq-{variant}{label}'
            (output / 'configs' / f'{preset}.json').write_text(
                json.dumps(config, indent=2) + '\n', encoding='utf-8')
            write_starters(output, f'qwen4-35b-a3b-gsq-{variant}mtp-{label}', f'start --preset {preset}')
    for action in ('start', 'stop', 'status', 'check'):
        write_starters(output, action.upper(), action)
