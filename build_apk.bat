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
  goto :failed
)
py -3.13 --version
if errorlevel 1 (
  echo [ERROR] Python 3.13 is required.
  goto :failed
)

if "%ANDROID_SDK_ROOT%"=="" if "%ANDROID_HOME%"=="" (
  echo [ERROR] Set ANDROID_SDK_ROOT to your Android SDK folder.
  echo Install Android SDK and NDK using Android Studio first.
  goto :failed
)
where java >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Java JDK was not found in PATH.
  goto :failed
)
where curl >nul 2>nul
if errorlevel 1 (
  echo [ERROR] curl was not found. Use Windows 10/11 with curl available.
  goto :failed
)
if not exist "tools\bundletool.jar" (
  echo [ERROR] Missing tools\bundletool.jar
  echo Download Google's Bundletool JAR from:
  echo https://github.com/google/bundletool/releases
  echo Save it as tools\bundletool.jar
  goto :failed
)

echo [1/5] Preparing Android Panda3D wheel...
if not exist "android_wheels" mkdir "android_wheels"
if not exist "android_wheels\panda3d-1.11.0-cp313-cp313-android_arm64.whl" (
  curl -L --fail --output "android_wheels\panda3d-1.11.0-cp313-cp313-android_arm64.whl" "https://rdb.name/panda3d-1.11.0-cp313-cp313-android_arm64.whl"
  if errorlevel 1 (
    echo [ERROR] Could not download the Android ARM64 Panda3D wheel.
    goto :failed
  )
)

echo [2/5] Installing host build tools...
py -3.13 -m pip install --upgrade pip setuptools wheel
if errorlevel 1 goto :failed
py -3.13 -m pip install --pre --upgrade panda3d
if errorlevel 1 (
  echo [ERROR] Could not install a Panda3D 1.11-capable host build.
  goto :failed
)

echo [3/5] Building Android App Bundle...
py -3.13 setup.py bdist_apps
if errorlevel 1 goto :failed

set "AAB="
for %%F in ("dist\*_android.aab") do set "AAB=%%~fF"
if not defined AAB (
  echo [ERROR] No Android .aab file was created in dist.
  goto :failed
)

if not exist "build" mkdir "build"
echo [4/5] Creating a local debug signing key if needed...
if not exist "build\csmobile-debug.keystore" (
  keytool -genkeypair -noprompt -v ^
    -keystore "build\csmobile-debug.keystore" ^
    -storepass android -keypass android ^
    -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 10000 ^
    -dname "CN=CSMobile, OU=Development, O=CSMobile, L=Local, S=Local, C=DE"
  if errorlevel 1 goto :failed
)

echo [5/5] Converting AAB to a universal APK...
java -jar "tools\bundletool.jar" build-apks ^
  --bundle "%AAB%" ^
  --output "build\csmobile.apks" ^
  --mode universal ^
  --ks "build\csmobile-debug.keystore" ^
  --ks-key-alias androiddebugkey ^
  --ks-pass pass:android ^
  --key-pass pass:android
if errorlevel 1 goto :failed

if exist "build\apks" rmdir /s /q "build\apks"
powershell -NoProfile -ExecutionPolicy Bypass -Command "Expand-Archive -LiteralPath 'build\csmobile.apks' -DestinationPath 'build\apks' -Force"
if errorlevel 1 goto :failed
if not exist "build\apks\universal.apk" (
  echo [ERROR] bundletool did not create universal.apk.
  goto :failed
)
copy /y "build\apks\universal.apk" "dist\CSMobile.apk" >nul
if errorlevel 1 goto :failed
if not exist "apks" mkdir "apks"
copy /y "dist\CSMobile.apk" "apks\CSMobile.apk" >nul
if errorlevel 1 goto :failed

echo.
echo [SUCCESS] APK created:
echo %CD%\apks\CSMobile.apk
echo.
echo This is a local debug-signed APK for testing, not a Play Store release.
pause
exit /b 0

:failed
echo.
echo [BUILD FAILED] Check the Android SDK/NDK, Python 3.13, Panda3D Android wheel and Bundletool setup.
pause
exit /b 1
