# CSMobile Rust migration

This folder contains the new native Rust implementation. The existing
Python/Panda3D version remains untouched while the port is developed on
`ai/chatgpt/rust-port`.

## Technology

- Rust workspace (edition 2024)
- Bevy 0.20.1 for the native 3D client
- `csmobile-core` for platform-independent gameplay/session rules
- Bevy UI widgets for the native menu, pause screen, settings and HUD

## Current migration milestone

The Rust client now includes:

- a styled main menu with training, settings and controls pages;
- a training arena rendered behind the native UI;
- a pause screen, resume flow and results screen;
- session results showing score, scanned targets, scan count and accuracy;
- configurable mouse/touch look sensitivity;
- first-person camera look using mouse movement, arrow keys or a right-side touch swipe;
- smooth WASD movement with acceleration, braking and optional sprint;
- a left-side virtual touch joystick;
- on-screen Scan and Pause buttons;
- 21 floating training targets for the three round goals;
- a pure Rust round/session state machine with unit tests.

The scanner is a non-combat training interaction. The prototype does not yet
contain multiplayer, weapon systems, imported character assets, the original
intro video, persistent profiles, or Android packaging.

## Build on Windows

Install the current stable Rust toolchain from <https://rustup.rs/>.

From the repository root:

```powershell
cd rust
cargo fmt --all
cargo test --workspace
cargo run -p csmobile-client
```

The first Bevy build downloads and compiles the engine dependencies and can
take significantly longer than later incremental builds.

## Controls

| Input | Action |
|---|---|
| W / A / S / D | Move |
| Mouse | Look around while the game has focus |
| Arrow keys | Alternate camera look |
| Left Shift | Move faster |
| Space or E | Scan the training target at the reticle |
| Escape | Pause or resume |
| Touch: left half | Virtual movement stick |
| Touch: right half | Swipe to look |
| On-screen SCAN / PAUSE | Scan a target / pause the session |

The mouse/touch look sensitivity can be changed in Settings. The game clamps
the player to the arena boundary. Full collision against cover geometry is a
later physics milestone.

## Validation

GitHub Actions runs `cargo fmt --all -- --check` and `cargo test --workspace`
on Windows for this migration branch. A successful CI run verifies compilation
and the Rust tests, but it does not replace testing the actual window, touch
controls, or Android build on a physical device.

## Porting order

1. Port the DTGE application lifecycle, clock, scene registry, and asset manager.
2. Port character and arena assets to glTF and load them through Bevy.
3. Add profiles and settings persistence.
4. Add an Android application wrapper and validate touch input on a physical device.
5. Port the intro video and logo pipeline.
6. Retire the Python/Panda3D entry point only after desktop and Android feature parity.

Do not delete or overwrite the legacy implementation until the Rust client has
passed its desktop and Android smoke tests.
