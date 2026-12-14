@echo off
setlocal EnableExtensions
title CSMobile Android APK Builder

cd /d "%~dp0"

echo.
echo  =========================================
echo       CSMOBILE - ANDROID APK BUILDER
echo  =========================================
echo.

where py >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python Launcher not found. Install Python 3.13.
  pause
  exit /b 1
)

py -3.13 --version
if errorlevel 1 (
  echo [ERROR] Python 3.13 is required.
  pause
  exit /b 1
)

if "%ANDROID_SDK_ROOT%"=="" if "%ANDROID_HOME%"=="" (
  echo [ERROR] Set ANDROID_SDK_ROOT to your Android SDK folder.
  echo Install Android SDK and NDK using Android Studio first.
  pause
  exit /b 1
)

where java >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Java JDK was not found in PATH.
  pause
  exit /b 1
)

if not exist "tools\bundletool.jar" (
  echo [ERROR] Missing tools\bundletool.jar
  echo Put Google's bundletool JAR at: tools\bundletool.jar
  pause
  exit /b 1
)

echo [1/4] Checking Python build dependencies...
py -3.13 -m pip install --upgrade pip setuptools wheel
if errorlevel 1 goto :failed

py -3.13 -m pip show panda3d >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Panda3D is not installed in Python 3.13.
  echo Install a Panda3D 1.11 Android-capable build before continuing.
  echo See the official Android build notes in README.md.
  goto :failed
)

echo [2/4] Building Android App Bundle with Panda3D...
py -3.13 setup.py bdist_apps
if errorlevel 1 goto :failed

set "AAB="
for %%F in ("dist\*_android.aab") do set "AAB=%%~fF"
if not defined AAB (
  echo [ERROR] No Android .aab file was created in dist.
  goto :failed
)

if not exist "build" mkdir "build"
if not exist "dist" mkdir "dist"

echo [3/4] Creating a local debug signing key if needed...
if not exist "build\csmobile-debug.keystore" (
  keytool -genkeypair -noprompt -v ^
    -keystore "build\csmobile-debug.keystore" ^
    -storepass android -keypass android ^
    -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 10000 ^
    -dname "CN=CSMobile, OU=Development, O=CSMobile, L=Local, S=Local, C=DE"
  if errorlevel 1 goto :failed
)

echo [4/4] Converting AAB to a universal APK...
java -jar "tools\bundletool.jar" build-apks ^
  --bundle "%AAB%" ^
  --output "build\csmobile.apks" ^
  --mode universal ^
  --ks "build\csmobile-debug.keystore" ^
  --ks-key-alias androiddebugkey ^
  --ks-pass pass:android ^
  --key-pass pass:android
if errorlevel 1 goto :failed

powershell -NoProfile -ExecutionPolicy Bypass -Command "Expand-Archive -LiteralPath 'build\csmobile.apks' -DestinationPath 'build\apks' -Force"
if errorlevel 1 goto :failed

if not exist "build\apks\universal.apk" (
  echo [ERROR] bundletool did not create universal.apk.
  goto :failed
)

copy /y "build\apks\universal.apk" "dist\CSMobile.apk" >nul
if errorlevel 1 goto :failed

echo.
echo [SUCCESS] APK created:
echo %CD%\dist\CSMobile.apk
echo.
echo This is a local debug-signed APK for testing, not a Play Store release.
pause
exit /b 0

:failed
echo.
echo [BUILD FAILED] Read the error above and check the Android SDK/NDK and Panda3D 1.11 setup.
pause
exit /b 1
