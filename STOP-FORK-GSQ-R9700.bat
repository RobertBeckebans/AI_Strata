@echo off
if exist "%~dp0deploy\STOP.bat" goto portable
call "%~dp0strata-fork.cmd" runtime stop --profile r9700-gsq-fork
pause
exit /b %errorlevel%
:portable
call "%~dp0deploy\STOP.bat" %*
exit /b %errorlevel%
