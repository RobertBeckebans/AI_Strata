#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
case "$(uname -s)" in
  MINGW*|MSYS*) ;;
  *) echo "This Windows gfx1201 bundle requires Git Bash on Windows; it contains no native Linux engine." >&2; exit 1 ;;
esac
unset PYTHONHOME PYTHONPATH VIRTUAL_ENV
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
export UV_CACHE_DIR="$ROOT/state/uv-cache"
exec "$ROOT/bin/uv.exe" run --offline --no-config --no-project --no-env-file --no-python-downloads --python "$ROOT/runtime/python/python.exe" python -B "$ROOT/runtime/portable.py" start --preset gsq-16gb-256k "$@"
