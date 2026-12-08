@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONNOUSERSITE=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "VIRTUAL_ENV="
set "UV_CACHE_DIR=%~dp0state\uv-cache"
"%~dp0bin\uv.exe" run --offline --no-config --no-project --no-env-file --no-python-downloads --python "%~dp0runtime\python\python.exe" python -B "%~dp0runtime\portable.py" start --preset gsq-cuda-16gb-768k %*
set "STRATA_RESULT=%errorlevel%"
if not "%STRATA_RESULT%"=="0" if "%~1"=="" pause
exit /b %STRATA_RESULT%
