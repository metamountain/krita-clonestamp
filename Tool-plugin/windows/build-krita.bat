@echo off
rem Build the clonestamp tool DLL for the official Krita 6.0.5 (Qt 6.11) Windows release.
rem Toolchain/flags mirror krita-src/build-tools/ci-scripts/windows.yml (windows-release-qt6);
rem deps come from the env611 prefix (Qt 6.11.3, the Qt that ships with Krita 6.0.5).
rem
rem   build-krita.bat            configure (first time) + build the tool (+ needed Krita libs)
rem   build-krita.bat full       build + install the complete Krita into install611
rem
rem The tool DLL is only ever distributed via the pykrita-loader zip (installed
rem as a Python plugin); never copy it into an installed Krita's
rem lib\kritaplugins\ (docs/CLAUDE.md hard rule).
setlocal
if "%KRITA_DEV%"=="" (set DEV=D:\_Code\Krita\dev) else (set DEV=%KRITA_DEV%)
if "%KRITA_SRC%"=="" set KRITA_SRC=D:\_Code\Krita\krita-src
call %DEV%\env611\env.bat || exit /b 1
set PATH=%DEV%\llvm-mingw\bin;%DEV%\cmake-3.31.8\bin;%DEV%\ninja;%PATH%
set BUILD=%DEV%\build611
set INSTALL=%DEV%\install611

if not exist %BUILD%\build.ninja (
  cmake -S %KRITA_SRC% -B %BUILD% -G Ninja ^
    -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ ^
    -DCMAKE_BUILD_TYPE=RelWithDebInfo ^
    -DCMAKE_PREFIX_PATH=%DEV%\env611\_install ^
    -DCMAKE_INSTALL_PREFIX=%INSTALL% ^
    -DBUILD_WITH_QT6=ON -DALLOW_UNSTABLE=QT6 ^
    -DHIDE_SAFE_ASSERTS=ON -DBUILD_TESTING=OFF ^
    -DKRITA_ENABLE_PCH=OFF || exit /b 1
)

if "%1"=="full" (
  cmake --build %BUILD% --target install || exit /b 1
) else (
  cmake --build %BUILD% --target kritatoolclonestamp || exit /b 1
)
echo BUILD OK