mod arena;

use bevy::prelude::*;

fn main() {
    App::new()
        .add_plugins(DefaultPlugins.set(WindowPlugin {
            primary_window: Some(Window {
                title: "CSMobile | Rust / Bevy".to_owned(),
                ..default()
            }),
            ..default()
        }))
        .add_plugins(arena::ArenaPlugin)
        .run();
}
