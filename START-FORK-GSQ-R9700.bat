@echo off
setlocal EnableExtensions DisableDelayedExpansion
if exist "%~dp0deploy\START.bat" goto portable
if not exist "%~dp0.strata-local\fork-gsq.json" (
    "%~dp0.strata-local\terminal\current\python\python.exe" "%~dp0tools\local\r9700_fork_setup.py"
    if errorlevel 1 goto failed
)
if not exist "%~dp0.strata-local\fork-profiles\r9700-gsq-fork.json" (
    call "%~dp0strata-fork.cmd" profile create r9700-gsq-fork --from-config "%~dp0.strata-local\fork-gsq.json"
    if errorlevel 1 goto failed
)
call "%~dp0strata-fork.cmd" runtime status --profile r9700-gsq-fork --output json 2>nul | "%~dp0.strata-local\terminal\current\python\python.exe" -c "import json,sys; sys.exit(0 if json.load(sys.stdin).get('generation_ready') is True else 1)" 2>nul
if not errorlevel 1 goto ready
call "%~dp0strata-fork.cmd" runtime start --profile r9700-gsq-fork --wait 300
if errorlevel 1 goto failed
:ready
echo Chat: http://127.0.0.1:8081/
exit /b 0
:failed
echo Could not start the Strata fork. See .strata-local\fork-gsq.engine.log.
pause
exit /b 1
:portable
call "%~dp0deploy\START.bat" %*
exit /b %errorlevel%
