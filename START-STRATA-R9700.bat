@echo off
setlocal EnableExtensions DisableDelayedExpansion
call "%~dp0strata-local.cmd" launch --family qwen4-35b-a3b --model UD-IQ4_XS --model-path "%~dp0models\qwen4-35b-a3b\Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf" --backend amd --gpu 0 --context 128k --kv int8 --parallel 1 --vision off --mtp on --access local --port 8081 --data-dir "%~dp0.strata-local" --save-preset R9700-Qwen4-128K --yes --no-tui %*
set "STRATA_RESULT=%errorlevel%"
if not "%STRATA_RESULT%"=="0" pause
exit /b %STRATA_RESULT%
