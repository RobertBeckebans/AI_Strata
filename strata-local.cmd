@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "STRATA_DATA_DIR=%~dp0.strata-local"
set "STRATA_COMPONENTS_DIR=%STRATA_DATA_DIR%\components"
set "STRATA_NO_PATH=1"
if not exist "%STRATA_DATA_DIR%\terminal\current\bin\strata.cmd" (
    echo Strata Terminal is missing from "%STRATA_DATA_DIR%\terminal\current". 1>&2
    exit /b 1
)
call "%STRATA_DATA_DIR%\terminal\current\bin\strata.cmd" %*
exit /b %errorlevel%
