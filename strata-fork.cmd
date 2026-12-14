@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "STRATA_NO_HANDOVER=1"
set "STRATA_PROFILE_DIR=%~dp0.strata-local\fork-profiles"
set "STRATA_RUNTIME_DIR=%~dp0.strata-local\fork-runtime"
set "STRATA_COMPONENTS_DIR=%~dp0.strata-local\components"
set "PYTHONNOUSERSITE=1"
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONDONTWRITEBYTECODE=1"
set "VIRTUAL_ENV="
set "UV_CACHE_DIR=%~dp0.strata-local\uv-cache"
"%~dp0deploy\bin\uv.exe" run --offline --no-config --no-project --no-env-file --no-python-downloads --python "%~dp0deploy\runtime\python\python.exe" python -B "%~dp0terminal\strata.py" %*
exit /b %errorlevel%
