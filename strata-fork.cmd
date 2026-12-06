@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "STRATA_NO_HANDOVER=1"
set "STRATA_PROFILE_DIR=%~dp0.strata-local\fork-profiles"
set "STRATA_RUNTIME_DIR=%~dp0.strata-local\fork-runtime"
set "STRATA_COMPONENTS_DIR=%~dp0.strata-local\components"
set "PYTHONNOUSERSITE=1"
set "PYTHONHOME="
set "PYTHONPATH="
"%~dp0.strata-local\terminal\current\python\python.exe" "%~dp0terminal\strata.py" %*
exit /b %errorlevel%
