$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..\anti-cheat")
cargo build --release
Write-Host "DTAC output: anti-cheat\target\release\ac.dll"