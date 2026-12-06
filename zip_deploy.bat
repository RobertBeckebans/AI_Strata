@echo off
setlocal
pushd "%~dp0" || exit /b 1

set "staged="
if not exist "deploy\" (
    echo [ERR] deploy folder is missing.
    goto :fail
)

set "sevenzip=%ProgramFiles%\7-Zip-Zstandard\7z.exe"
if not exist "%sevenzip%" set "sevenzip=7z.exe"
for /f "tokens=1,2" %%D in ('powershell.exe -NoProfile -Command "(Get-Date -Format yyyyMMdd-HHmmss) + ' ' + [guid]::NewGuid().ToString('N')"') do (
    set "archive=strata-%%D.zstd.zip"
    set "staged=strata-%%E.tmp"
)
if not defined staged goto :fail
if exist "%archive%" goto :fail

"%sevenzip%" a -tzip -mm=ZSTD -mx=3 -mmt=8 "%staged%" "deploy" "-x!deploy\state" "-xr!__pycache__" "-xr!*.pyc"
if errorlevel 1 goto :fail
move "%staged%" "%archive%" >nul || goto :fail
echo Created "%~dp0%archive%"
popd
exit /b 0

:fail
if defined staged if exist "%staged%" del /q "%staged%"
popd
exit /b 1
