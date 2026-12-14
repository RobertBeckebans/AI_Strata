@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "STRATA_SRC=%~dp0"
if not defined STRATA_UV set "STRATA_UV=%STRATA_SRC%deploy\bin\uv.exe"
set "UV_CACHE_DIR=%STRATA_SRC%.strata-local\uv-cache"
set "PYTHONHOME="
set "PYTHONPATH="
set "VIRTUAL_ENV="
if not defined STRATA_VCVARS set "STRATA_VCVARS=C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat"
call "%STRATA_VCVARS%" >nul || exit /b 2
"%STRATA_UV%" run --offline --no-config --no-project --no-env-file --no-python-downloads --python "%STRATA_SRC%deploy\runtime\python\python.exe" python -B "%STRATA_SRC%tools\local\r9700_deploy.py" --uv "%STRATA_UV%" %*
exit /b %errorlevel%
