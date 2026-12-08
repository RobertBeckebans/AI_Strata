@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "STRATA_SRC=%~dp0"
if not defined STRATA_VCVARS set "STRATA_VCVARS=C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat"
if not defined STRATA_CUDA_ROOT set "STRATA_CUDA_ROOT=%CUDA_PATH%"
if not exist "%STRATA_CUDA_ROOT%\bin\nvcc.exe" (
    echo CUDA Toolkit not found. Set STRATA_CUDA_ROOT to its installation folder. 1>&2
    exit /b 2
)
if not defined STRATA_CUDA_ARCHS set "STRATA_CUDA_ARCHS=75-real;86-real;89-real;120-real;120-virtual"
if not defined STRATA_BUILD_JOBS set "STRATA_BUILD_JOBS=4"
call "%STRATA_VCVARS%" >nul || exit /b 2
set "STRATA_BUILD=%STRATA_SRC%.strata-local\build-fork-cuda"
cmake -G Ninja -S "%STRATA_SRC%engine" -B "%STRATA_BUILD%" -DCMAKE_BUILD_TYPE=Release -DSTRATA_ENABLE_CUDA=ON -DSTRATA_ENABLE_HIP=OFF -DSTRATA_BUILD_TESTS=OFF -DSTRATA_BUILD_SPLIT=OFF -DSTRATA_NATIVE_EXPERTS=ON -DSTRATA_PORTABLE=ON -DSTRATA_GEOMETRY=q4_lite -DSTRATA_WINDOW_MAX_T=64 "-DCMAKE_CUDA_ARCHITECTURES=%STRATA_CUDA_ARCHS%" "-DCMAKE_CUDA_COMPILER=%STRATA_CUDA_ROOT%\bin\nvcc.exe" "-DCUDAToolkit_ROOT=%STRATA_CUDA_ROOT%" || exit /b 1
cmake --build "%STRATA_BUILD%" --target strata strata-device -j %STRATA_BUILD_JOBS%
exit /b %errorlevel%
