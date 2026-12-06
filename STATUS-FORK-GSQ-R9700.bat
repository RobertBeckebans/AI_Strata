@echo off
if exist "%~dp0deploy\STATUS.bat" goto portable
call "%~dp0strata-fork.cmd" runtime status --profile r9700-gsq-fork
pause
exit /b %errorlevel%
:portable
call "%~dp0deploy\STATUS.bat" %*
exit /b %errorlevel%
