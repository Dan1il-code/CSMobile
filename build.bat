@echo off
setlocal EnableExtensions DisableDelayedExpansion
title CSMobile - Android APK Builder
cd /d "%~dp0" || goto :failed

echo.
echo  =============================================
echo          CSMOBILE - ANDROID APK BUILDER
echo  =============================================
echo.

rem ---- Required project files ----
if not exist "setup.py" (
    echo [ERROR] setup.py was not found. Run this script from the CSMobile folder.
    goto :failed
)
if not exist "android-requirements.txt" (
    echo [ERROR] android-requirements.txt was not found.
    goto :failed
)
if not exist "intro.mp4" (
    echo [ERROR] intro.mp4 was not found in the project root.
    echo Add the intro video beside main.py before building the APK.
    goto :failed
)
echo [OK] intro.mp4 will be packaged into the Android app.

rem ---- Python 3.13 ----
where py >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python Launcher "py" was not found.
    echo Install Python 3.13 and enable the Python Launcher.
    goto :failed
)
py -3.13 -c "import sys; sys.exit(0 if sys.version_info[:2] == (3, 13) else 1)" >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python 3.13 is required.
    py -0p
    goto :failed
)
echo [OK] Python 3.13

rem ---- Android SDK ----
if not defined ANDROID_SDK_ROOT if defined ANDROID_HOME set "ANDROID_SDK_ROOT=%ANDROID_HOME%"
if not defined ANDROID_SDK_ROOT if defined LOCALAPPDATA if exist "%LOCALAPPDATA%\Android\Sdk" set "ANDROID_SDK_ROOT=%LOCALAPPDATA%\Android\Sdk"
if not defined ANDROID_SDK_ROOT (
    echo [ERROR] Android SDK was not found.
    echo Set ANDROID_SDK_ROOT to your Android SDK folder.
    echo Example: C:\Users\YOUR_USER\AppData\Local\Android\Sdk
    goto :failed
)
if not exist "%ANDROID_SDK_ROOT%\" (
    echo [ERROR] Android SDK folder does not exist:
    echo %ANDROID_SDK_ROOT%
    goto :failed
)
echo [OK] Android SDK: %ANDROID_SDK_ROOT%
if not exist "%ANDROID_SDK_ROOT%\ndk" (
    echo [WARNING] No NDK folder was found under the Android SDK.
    echo Install an NDK version from Android Studio SDK Manager if the build reports it missing.
)

rem ---- Java and download tools ----
where java >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Java was not found in PATH. Install a JDK.
    goto :failed
)
where keytool >nul 2>nul
if errorlevel 1 (
    echo [ERROR] keytool was not found. Check your JDK installation and PATH.
    goto :failed
)
where curl >nul 2>nul
if errorlevel 1 (
    echo [ERROR] curl was not found. Windows 10/11 normally includes curl.
    goto :failed
)
where powershell >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Windows PowerShell was not found.
    goto :failed
)
java -version
echo [OK] Java, keytool, curl and PowerShell

rem ---- Bundletool ----
if not defined BUNDLETOOL_JAR set "BUNDLETOOL_JAR=%~dp0tools\bundletool.jar"
if not exist "%BUNDLETOOL_JAR%" (
    echo [ERROR] Bundletool JAR was not found:
    echo %BUNDLETOOL_JAR%
    echo Place Google's bundletool-all JAR at tools\bundletool.jar
    echo or set the BUNDLETOOL_JAR environment variable.
    goto :failed
)

rem ---- Android Panda3D wheel ----
if not exist "android_wheels" mkdir "android_wheels"
set "PANDA_WHEEL=android_wheels\panda3d-1.11.0-cp313-cp313-android_arm64.whl"
set "PANDA_WHEEL_URL=https://rdb.name/panda3d-1.11.0-cp313-cp313-android_arm64.whl"
if defined CSMOBILE_ANDROID_WHEEL_URL set "PANDA_WHEEL_URL=%CSMOBILE_ANDROID_WHEEL_URL%"

if exist "%PANDA_WHEEL%" (
    py -3.13 -c "import zipfile,sys; sys.exit(0 if zipfile.is_zipfile(sys.argv[1]) else 1)" "%PANDA_WHEEL%" >nul 2>nul
    if errorlevel 1 (
        echo [WARNING] Existing Android wheel is invalid. Removing it...
        del /q "%PANDA_WHEEL%"
    )
)
if not exist "%PANDA_WHEEL%" (
    echo [1/6] Downloading Panda3D Android ARM64 wheel...
    curl --fail --location --retry 3 --retry-delay 2 --output "%PANDA_WHEEL%.download" "%PANDA_WHEEL_URL%"
    if errorlevel 1 (
        echo [ERROR] Android wheel download failed.
        echo Check the URL or set CSMOBILE_ANDROID_WHEEL_URL to a compatible CPython 3.13 ARM64 wheel.
        if exist "%PANDA_WHEEL%.download" del /q "%PANDA_WHEEL%.download"
        goto :failed
    )
    py -3.13 -c "import zipfile,sys; sys.exit(0 if zipfile.is_zipfile(sys.argv[1]) else 1)" "%PANDA_WHEEL%.download"
    if errorlevel 1 (
        echo [ERROR] Downloaded file is not a valid wheel archive.
        del /q "%PANDA_WHEEL%.download"
        goto :failed
    )
    move /y "%PANDA_WHEEL%.download" "%PANDA_WHEEL%" >nul
    if errorlevel 1 goto :failed
) else (
    echo [OK] Android wheel already exists.
)

rem ---- Host build tools ----
echo [2/6] Installing host build tools...
py -3.13 -m pip install --upgrade pip setuptools wheel
if errorlevel 1 (
    echo [ERROR] Could not update Python build tools.
    goto :failed
)
py -3.13 -m pip install --pre --upgrade --extra-index-url https://archive.panda3d.org/ "panda3d==1.11.0.dev4085+shaderpipeline.388"
if errorlevel 1 (
    echo [ERROR] Could not install the Panda3D 1.11 host build from the official development index.
    echo Check your internet connection and Python 3.13 wheel compatibility.
    goto :failed
)

rem ---- Clean stale build outputs ----
echo [3/6] Preparing build folders...
if not exist "dist" mkdir "dist"
if not exist "build" mkdir "build"
if exist "build\apks" rmdir /s /q "build\apks"
if exist "build\csmobile.apks" del /q "build\csmobile.apks"
if exist "build\csmobile-apks.zip" del /q "build\csmobile-apks.zip"
if exist "dist\*_android.aab" del /q "dist\*_android.aab"

rem ---- Build Android App Bundle ----
echo [4/6] Building Android App Bundle...
py -3.13 setup.py bdist_apps
if errorlevel 1 (
    echo [ERROR] Panda3D bdist_apps failed. Read the error messages above.
    goto :failed
)

set "AAB="
for /f "delims=" %%F in ('dir /b /a-d /o-d "dist\*_android.aab" 2^>nul') do if not defined AAB set "AAB=%CD%\dist\%%F"
if not defined AAB (
    echo [ERROR] Build completed but no dist\*_android.aab file was created.
    goto :failed
)
echo [OK] AAB: %AAB%

rem ---- Create or reuse local debug key ----
echo [5/6] Preparing local debug signing key...
if not exist "build\csmobile-debug.keystore" (
    keytool -genkeypair -noprompt -v ^
        -keystore "build\csmobile-debug.keystore" ^
        -storepass android -keypass android ^
        -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 10000 ^
        -dname "CN=CSMobile, OU=Development, O=CSMobile, L=Local, S=Local, C=DE"
    if errorlevel 1 (
        echo [ERROR] Could not create the debug signing key.
        goto :failed
    )
)

rem ---- Convert AAB to universal APK ----
echo [6/6] Converting AAB to a universal APK...
java -jar "%BUNDLETOOL_JAR%" build-apks ^
    --bundle "%AAB%" ^
    --output "build\csmobile.apks" ^
    --mode universal ^
    --ks "build\csmobile-debug.keystore" ^
    --ks-key-alias androiddebugkey ^
    --ks-pass pass:android ^
    --key-pass pass:android
if errorlevel 1 (
    echo [ERROR] Bundletool could not create the APK archive.
    goto :failed
)

rem .apks is a ZIP archive, so copy it to a .zip name for Expand-Archive.
copy /y "build\csmobile.apks" "build\csmobile-apks.zip" >nul
if errorlevel 1 goto :failed
powershell -NoProfile -ExecutionPolicy Bypass -Command "Expand-Archive -LiteralPath 'build\csmobile-apks.zip' -DestinationPath 'build\apks' -Force"
if errorlevel 1 (
    echo [ERROR] Could not extract the universal APK from the Bundletool archive.
    goto :failed
)
if not exist "build\apks\universal.apk" (
    echo [ERROR] Bundletool archive does not contain universal.apk.
    goto :failed
)
powershell -NoProfile -Command "if ((Get-Item 'build\apks\universal.apk').Length -lt 100000) { exit 1 }"
if errorlevel 1 (
    echo [ERROR] The generated APK is unexpectedly small or empty.
    goto :failed
)

if not exist "apks" mkdir "apks"
copy /y "build\apks\universal.apk" "dist\CSMobile.apk" >nul
if errorlevel 1 goto :failed
copy /y "build\apks\universal.apk" "apks\CSMobile.apk" >nul
if errorlevel 1 goto :failed

echo.
echo  =============================================
echo             BUILD COMPLETED
echo  =============================================
echo APK: %CD%\apks\CSMobile.apk
echo AAB: %AAB%
echo.
echo This is a debug-signed test build, not a Play Store release.
echo Keep the debug keystore private and do not use it as a release key.
pause
exit /b 0

:failed
echo.
echo  =============================================
echo                BUILD FAILED
echo  =============================================
echo Review the first error message above.
echo Check Python 3.13, Android SDK/NDK, Java JDK,
echo the Android wheel and tools\bundletool.jar.
pause
exit /b 1
