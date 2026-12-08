@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "PYTHONHOME="
set "PYTHONPATH="
set "VIRTUAL_ENV="
set "PYTHONNOUSERSITE=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "UV_CACHE_DIR=%~dp0.strata-local\uv-cache"
"%~dp0deploy\bin\uv.exe" run --offline --no-config --no-project --no-env-file --no-python-downloads --python "%~dp0deploy\runtime\python\python.exe" python -B "%~dp0tools\local\r9700_deploy.py" --add-cuda %*
exit /b %errorlevel%
