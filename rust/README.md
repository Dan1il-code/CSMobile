# CSMobile Rust migration

This folder is the new native Rust implementation. The existing Python/Panda3D
version remains untouched while the port is developed on the
`ai/chatgpt/rust-port` branch.

## Technology

- Rust workspace (edition 2024)
- Bevy 0.20.1 for the native 3D client
- `csmobile-core` for platform-independent gameplay/session rules

## Current migration milestone

The first milestone contains:

- a Bevy desktop client with a procedural 3D training arena;
- first-person movement using WASD and left/right arrow keys;
- a scan action on Space that checks alignment with floating training targets;
- a pure Rust round/session state machine with unit tests.

This is a migration foundation, not a feature-complete replacement yet. The
intro video, logo, imported character/drone assets, settings/profile UI,
touch controls, Android packaging, and the remaining DTGE systems still need
to be ported and verified.

## Build on Windows

Install the current stable Rust toolchain from <https://rustup.rs/>.

From the repository root:

```powershell
cd rust
cargo fmt --all
cargo test -p csmobile-core
cargo run -p csmobile-client
```

The first Bevy build downloads and compiles the engine dependencies and can
take significantly longer than later incremental builds.

## Controls

| Input | Action |
|---|---|
| W / A / S / D | Move |
| Left / Right arrows | Turn |
| Space | Scan the target under the center of the view |

The scanner is a fictional, non-combat training mechanic. Scan results and
session progress are currently written to the application log.

## Porting order

1. Keep session, profile, settings, and other domain rules independent of the renderer.
2. Port the DTGE application lifecycle, clock, scene registry, and asset manager.
3. Rebuild the main menu and HUD in native Bevy UI.
4. Port the character, arena, and drone assets to glTF and load them through Bevy.
5. Add touch input and the Android application wrapper; validate on a physical device.
6. Retire the Python/Panda3D entry point only after feature parity and build checks.

Do not delete or overwrite the legacy implementation until the Rust client has
passed its desktop and Android smoke tests.
