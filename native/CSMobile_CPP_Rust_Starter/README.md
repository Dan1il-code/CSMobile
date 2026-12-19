# CSMobile C++ / Rust Starter 0.5.0 — DTAC 0.1.0

This is a starter architecture, not a finished shooter. It provides a C++20 engine skeleton, Visual Studio/CMake entry point, Rust security library and core state-transition tests. Existing assets/gameplay are not migrated in this starter.

## Visual Studio 2026
Install the Desktop development with C++ workload, MSVC, Windows SDK and CMake tools. Install Rust from https://rustup.rs/ and ensure cargo --version works.

Open CSMobile.sln in Visual Studio 2026 (or use File > Open > Folder). Select the windows-vs CMake preset. Build csmobile and run csmobile_tests.

PowerShell:
```powershell
cmake --preset windows-vs
cmake --build --preset windows-debug
ctest --preset windows-tests
```
If CMake does not recognize Visual Studio 18 2026, update CMake or select a generator supported by the installed version.

## DTAC Windows DLL
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\build_dtac_windows.ps1
```
Cargo produces anti-cheat\target\release\ac.dll. dtac_ffi.h defines the C ABI. Linking the import library into the game is a later integration step.

## Android ARM64
Install Android SDK/NDK and Ninja; set ANDROID_NDK_HOME. Then:
```bash
rustup target add aarch64-linux-android
bash scripts/build_dtac_android.sh
```
Rust output is libac.so, not ac.dll. JNI and APK packaging are subsequent milestones.

## DTAC 0.1.0
ABI version, initialize/shutdown, SHA-256 file integrity verification, security event logging and last-error retrieval. DTAC is user-mode and transparent: no kernel drivers, stealth, process injection or inspection of unrelated processes. Server-authoritative rules remain necessary.

## Layout
include/ public headers; src/core/ engine foundation; src/platform/ adapters; anti-cheat/ Rust crate; tests/ C++ tests; scripts/ build helpers.
