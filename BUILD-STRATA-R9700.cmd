@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "STRATA_SRC=%~dp0"
rem The private Windows SDK can live at the checkout root or under terminal.
set "SDK_PYTHON=%STRATA_SRC%.rocm-win\Scripts\python.exe"
if not exist "%SDK_PYTHON%" set "SDK_PYTHON=%STRATA_SRC%terminal\.rocm-win\Scripts\python.exe"
if not defined STRATA_ROCM_ROOT if exist "%SDK_PYTHON%" (
    for /f "delims=" %%R in ('"%SDK_PYTHON%" -m rocm_sdk path --root') do set "STRATA_ROCM_ROOT=%%R"
)
if not exist "%STRATA_ROCM_ROOT%\lib\llvm\bin\clang++.exe" (
    echo Private ROCm SDK is missing. See R9700-FORK-START.txt. 1>&2
    exit /b 2
)
if not defined STRATA_VCVARS set "STRATA_VCVARS=C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat"
if not exist "%STRATA_VCVARS%" exit /b 2
call "%STRATA_VCVARS%" >nul || exit /b 2
set "HIP_PLATFORM=amd"
set "HIP_PATH=%STRATA_ROCM_ROOT%"
set "ROCM_PATH=%STRATA_ROCM_ROOT%"
set "PATH=%STRATA_ROCM_ROOT%\bin;%STRATA_ROCM_ROOT%\lib\llvm\bin;%PATH%"
set "ROCM_F=%STRATA_ROCM_ROOT:\=/%"
set "STRATA_BUILD=%STRATA_SRC%.strata-local\build-fork-hip102"
>"%STRATA_SRC%.strata-local\rocm-root.txt" echo %STRATA_ROCM_ROOT%
set "RECONFIGURE="
if exist "%STRATA_BUILD%\CMakeCache.txt" (
    findstr /L /I /C:"=%ROCM_F%/lib/llvm/bin/clang++.exe" "%STRATA_BUILD%\CMakeCache.txt" >nul || set "RECONFIGURE=--fresh"
)
cmake %RECONFIGURE% -G Ninja -S "%STRATA_SRC%engine" -B "%STRATA_BUILD%" -DCMAKE_BUILD_TYPE=Release -DSTRATA_ENABLE_HIP=ON -DSTRATA_ENABLE_CUDA=OFF -DSTRATA_BUILD_TESTS=OFF -DSTRATA_BUILD_SPLIT=OFF -DSTRATA_NATIVE_EXPERTS=ON -DSTRATA_PORTABLE=ON -DSTRATA_GEOMETRY=q4_lite -DSTRATA_WINDOW_MAX_T=16 -DCMAKE_HIP_ARCHITECTURES=gfx1201 "-DCMAKE_C_COMPILER=%ROCM_F%/lib/llvm/bin/clang.exe" "-DCMAKE_CXX_COMPILER=%ROCM_F%/lib/llvm/bin/clang++.exe" "-DCMAKE_HIP_COMPILER=%ROCM_F%/lib/llvm/bin/clang++.exe" "-DCMAKE_HIP_COMPILER_ROCM_ROOT=%ROCM_F%" "-DCMAKE_PREFIX_PATH=%ROCM_F%" "-DCMAKE_HIP_FLAGS=--rocm-path=%ROCM_F% --rocm-device-lib-path=%ROCM_F%/lib/llvm/amdgcn/bitcode" || exit /b 1
cmake --build "%STRATA_BUILD%" --target strata strata-device -j 6 || exit /b 1
cmake -G Ninja -S "%STRATA_SRC%terminal\tools\vision" -B "%STRATA_SRC%.strata-local\build-fork-vision" -DCMAKE_BUILD_TYPE=Release -DSTRATA_PORTABLE=ON -DSTRATA_VISION_CUDA=OFF -DSTRATA_VISION_HIP=OFF -DCMAKE_C_COMPILER=cl -DCMAKE_CXX_COMPILER=cl || exit /b 1
cmake --build "%STRATA_SRC%.strata-local\build-fork-vision" --target strata-vision -j 6
exit /b %errorlevel%
