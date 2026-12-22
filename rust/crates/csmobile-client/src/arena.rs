use bevy::prelude::*;
use csmobile_core::{SessionState, TrainingSession};

const SCAN_ALIGNMENT_THRESHOLD: f32 = 0.965_925_8;
const SCAN_MAX_DISTANCE: f32 = 30.0;

pub struct ArenaPlugin;

impl Plugin for ArenaPlugin {
    fn build(&self, app: &mut App) {
        app.init_resource::<ActiveSession>()
            .add_systems(Startup, (setup_arena, begin_session))
            .add_systems(
                Update,
                (move_player, scan_targets, tick_session),
            );
    }
}

#[derive(Component)]
struct PlayerCamera;

#[derive(Component)]
struct ScanTarget;

#[derive(Resource)]
struct ActiveSession {
    session: TrainingSession,
    last_state: SessionState,
}

impl Default for ActiveSession {
    fn default() -> Self {
        Self {
            session: TrainingSession::default(),
            last_state: SessionState::Ready,
        }
    }
}

fn begin_session(mut state: ResMut<ActiveSession>) {
    state.session.start();
    state.last_state = state.session.state();
    info!("CSMobile training session started.");
}

fn setup_arena(
    mut commands: Commands,
    mut meshes: ResMut<Assets<Mesh>>,
    mut materials: ResMut<Assets<StandardMaterial>>,
) {
    // Camera and initial spawn point.
    commands.spawn((
        Name::new("Player camera"),
        PlayerCamera,
        Camera3d::default(),
        Transform::from_xyz(0.0, 1.7, 9.0).looking_at(
            Vec3::new(0.0, 1.6, 0.0),
            Vec3::Y,
        ),
    ));

    // Procedural training arena. These meshes are intentionally simple for
    // the first migration milestone; imported assets are connected later.
    spawn_box(
        &mut commands,
        &mut meshes,
        &mut materials,
        Vec3::new(0.0, -0.15, 0.0),
        Vec3::new(26.0, 0.3, 26.0),
        Color::srgb(0.105, 0.145, 0.165),
    );

    let wall_color = Color::srgb(0.045, 0.085, 0.105);
    spawn_box(
        &mut commands,
        &mut meshes,
        &mut materials,
        Vec3::new(0.0, 3.0, -12.7),
        Vec3::new(25.4, 6.0, 0.35),
        wall_color,
    );
    spawn_box(
        &mut commands,
        &mut meshes,
        &mut materials,
        Vec3::new(0.0, 3.0, 12.7),
        Vec3::new(25.4, 6.0, 0.35),
        wall_color,
    );
    spawn_box(
        &mut commands,
        &mut meshes,
        &mut materials,
        Vec3::new(-12.7, 3.0, 0.0),
        Vec3::new(0.35, 6.0, 25.4),
        wall_color,
    );
    spawn_box(
        &mut commands,
        &mut meshes,
        &mut materials,
        Vec3::new(12.7, 3.0, 0.0),
        Vec3::new(0.35, 6.0, 25.4),
        wall_color,
    );

    // Cover blocks and teal arena markers.
    let cover_color = Color::srgb(0.12, 0.19, 0.21);
    for (x, z) in [
        (-7.0, -2.0),
        (-3.5, 3.2),
        (3.5, 3.2),
        (7.0, -2.0),
        (-6.0, 7.0),
        (6.0, 7.0),
    ] {
        spawn_box(
            &mut commands,
            &mut meshes,
            &mut materials,
            Vec3::new(x, 0.7, z),
            Vec3::new(1.5, 1.4, 1.3),
            cover_color,
        );
    }

    for x in [-10.0, -5.0, 0.0, 5.0, 10.0] {
        spawn_box(
            &mut commands,
            &mut meshes,
            &mut materials,
            Vec3::new(x, 0.025, 0.0),
            Vec3::new(0.025, 0.025, 21.0),
            Color::srgb(0.16, 0.28, 0.30),
        );
    }
    for z in [-10.0, -5.0, 0.0, 5.0, 10.0] {
        spawn_box(
            &mut commands,
            &mut meshes,
            &mut materials,
            Vec3::new(0.0, 0.026, z),
            Vec3::new(21.0, 0.025, 0.025),
            Color::srgb(0.16, 0.28, 0.30),
        );
    }

    // Five floating scan targets. They are markers, not combat actors.
    let target_mesh = meshes.add(Sphere::new(0.42).mesh().uv(24, 16));
    let target_material = materials.add(StandardMaterial {
        base_color: Color::srgb(0.14, 0.82, 0.78),
        metallic: 0.55,
        perceptual_roughness: 0.28,
        ..default()
    });

    for position in [
        Vec3::new(0.0, 1.7, 0.0),
        Vec3::new(-8.0, 2.0, -5.0),
        Vec3::new(8.0, 2.0, -5.0),
        Vec3::new(-8.0, 1.8, 6.0),
        Vec3::new(8.0, 1.8, 6.0),
    ] {
        commands.spawn((
            Name::new("Training scan target"),
            ScanTarget,
            Mesh3d(target_mesh.clone()),
            MeshMaterial3d(target_material.clone()),
            Transform::from_translation(position),
        ));
    }

    commands.spawn((
        DirectionalLight {
            illuminance: 11_000.0,
            shadow_maps_enabled: true,
            ..default()
        },
        Transform::from_rotation(Quat::from_euler(
            EulerRot::XYZ,
            -0.85,
            -0.55,
            0.0,
        )),
    ));
}

fn spawn_box(
    commands: &mut Commands,
    meshes: &mut Assets<Mesh>,
    materials: &mut Assets<StandardMaterial>,
    position: Vec3,
    size: Vec3,
    color: Color,
) {
    commands.spawn((
        Mesh3d(meshes.add(Cuboid::new(size.x, size.y, size.z))),
        MeshMaterial3d(materials.add(color)),
        Transform::from_translation(position),
    ));
}

fn move_player(
    time: Res<Time>,
    keyboard: Res<ButtonInput<KeyCode>>,
    mut players: Query<&mut Transform, With<PlayerCamera>>,
) {
    let dt = time.delta_secs();
    for mut transform in &mut players {
        let mut movement = Vec3::ZERO;
        let forward = transform.rotation * Vec3::NEG_Z;
        let right = transform.rotation * Vec3::X;

        if keyboard.pressed(KeyCode::KeyW) {
            movement += forward;
        }
        if keyboard.pressed(KeyCode::KeyS) {
            movement -= forward;
        }
        if keyboard.pressed(KeyCode::KeyD) {
            movement += right;
        }
        if keyboard.pressed(KeyCode::KeyA) {
            movement -= right;
        }

        transform.translation += movement.normalize_or_zero() * (5.0 * dt);

        let turn = (if keyboard.pressed(KeyCode::ArrowRight) { 1.0 } else { 0.0 })
            - (if keyboard.pressed(KeyCode::ArrowLeft) { 1.0 } else { 0.0 });
        transform.rotate_y(turn * 1.8 * dt);
    }
}

fn scan_targets(
    keyboard: Res<ButtonInput<KeyCode>>,
    players: Query<&Transform, With<PlayerCamera>>,
    targets: Query<&Transform, With<ScanTarget>>,
    mut state: ResMut<ActiveSession>,
) {
    if !keyboard.just_pressed(KeyCode::Space) {
        return;
    }

    let Some(player) = players.iter().next() else {
        return;
    };

    if !state.session.record_scan() {
        return;
    }

    let forward = (player.rotation * Vec3::NEG_Z).normalize_or_zero();
    let nearest_target = targets
        .iter()
        .filter_map(|target| {
            let offset = target.translation - player.translation;
            let distance = offset.length();
            if distance <= f32::EPSILON || distance > SCAN_MAX_DISTANCE {
                return None;
            }

            let alignment = forward.dot(offset / distance);
            (alignment >= SCAN_ALIGNMENT_THRESHOLD).then_some(distance)
        })
        .min_by(f32::total_cmp);

    if let Some(distance) = nearest_target {
        let points = state.session.record_tag();
        info!("Target scanned at {distance:.1} m. +{points} points.");
    } else {
        info!("Scan complete: no target aligned with the reticle.");
    }
}

fn tick_session(time: Res<Time>, mut state: ResMut<ActiveSession>) {
    let snapshot = state.session.update(time.delta_secs());
    if snapshot.state != state.last_state {
        info!(
            "Session state: {:?} | round {}/{} | score {}",
            snapshot.state,
            snapshot.round_number,
            snapshot.round_count,
            snapshot.score
        );
        state.last_state = snapshot.state;
    }
}
