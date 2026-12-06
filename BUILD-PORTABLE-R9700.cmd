@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "STRATA_SRC=%~dp0"
if not defined STRATA_UV set "STRATA_UV=uv.exe"
set "UV_CACHE_DIR=%STRATA_SRC%.strata-local\uv-cache"
set "PYTHONHOME="
set "PYTHONPATH="
set "VIRTUAL_ENV="
if not defined STRATA_VCVARS set "STRATA_VCVARS=C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat"
call "%STRATA_VCVARS%" >nul || exit /b 2
set /p STRATA_ROCM_ROOT=<"%STRATA_SRC%.strata-local\rocm-root.txt"
"%STRATA_UV%" run --offline --no-config --no-project --no-env-file --no-python-downloads --python "%STRATA_SRC%.strata-local\terminal\current\python\python.exe" python -B "%STRATA_SRC%terminal\tools\hip\package_windows.py" --build "%STRATA_SRC%.strata-local\build-fork-hip102" --rocm "%STRATA_ROCM_ROOT%" --archs gfx1201 --rocm-version 10.2.0a20260930 --vision-cpu "%STRATA_SRC%.strata-local\build-fork-vision\bin\strata-vision.exe" --out "%STRATA_SRC%.strata-local\portable-engine"
if errorlevel 1 exit /b 1
"%STRATA_UV%" run --offline --no-config --no-project --no-env-file --no-python-downloads --python "%STRATA_SRC%.strata-local\terminal\current\python\python.exe" python -B "%STRATA_SRC%tools\local\r9700_deploy.py" --uv "%STRATA_UV%" %*
exit /b %errorlevel%
