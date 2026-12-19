#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../anti-cheat"
rustup target add aarch64-linux-android
cargo build --release --target aarch64-linux-android
echo "DTAC output: target/aarch64-linux-android/release/libac.so"