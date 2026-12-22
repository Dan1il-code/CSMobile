use bevy::{
    input::{
        mouse::{AccumulatedMouseMotion, MouseButton},
        touch::Touches,
    },
    prelude::*,
    window::PrimaryWindow,
};
use csmobile_core::{SessionState, TrainingSession};

use crate::ui::{
    CombatFeedbackReadout, GameScreen, GameSettings, HudReadout, PulseFireControl, ResultsReadout,
    SessionCommand, WeaponReadout,
};

const ARENA_LIMIT: f32 = 11.6;
const TOUCH_STICK_RADIUS: f32 = 88.0;
const PULSE_ENERGY_COST: f32 = 8.0;
const PULSE_FIRE_INTERVAL: f32 = 0.22;
const PULSE_SPEED: f32 = 34.0;
const PULSE_LIFETIME: f32 = 1.15;
const PULSE_HIT_RADIUS: f32 = 0.56;
const EMITTER_RECHARGE_TIME: f32 = 1.15;

pub struct ArenaPlugin;

impl Plugin for ArenaPlugin {
    fn build(&self, app: &mut App) {
        app.init_resource::<ActiveSession>()
            .init_resource::<TouchControls>()
            .init_resource::<PulseEmitter>()
            .init_resource::<CombatFeedback>()
            .add_systems(Startup, setup_arena)
            .add_systems(
                Update,
                (
                    apply_session_command,
                    collect_touch_controls,
                    look_player,
                    move_player,
                    fire_pulses,
                    move_pulses,
                    animate_impacts,
                    tick_session,
                    update_hud,
                    animate_targets,
                )
                    .chain(),
            );
    }
}

#[derive(Component)]
struct PlayerCamera;

#[derive(Component)]
struct PlayerMotion {
    yaw: f32,
    pitch: f32,
    velocity: Vec3,
}

impl Default for PlayerMotion {
    fn default() -> Self {
        Self {
            yaw: 0.0,
            pitch: 0.0,
            velocity: Vec3::ZERO,
        }
    }
}

#[derive(Component)]
struct ScanTarget;

#[derive(Component)]
struct PulseProjectile {
    velocity: Vec3,
    remaining: f32,
}

#[derive(Component)]
struct PulseImpact {
    remaining: f32,
}

#[derive(Component)]
struct TargetMotion {
    base_y: f32,
    phase: f32,
}

#[derive(Resource, Default)]
struct TouchControls {
    /// X is strafe, positive Y is forward. Values are clamped to unit length.
    movement: Vec2,
    /// Relative movement from the right-hand touch area.
    look_delta: Vec2,
}

#[derive(Resource)]
struct PulseEmitter {
    energy: f32,
    fire_cooldown: f32,
    recharge_remaining: f32,
}

impl Default for PulseEmitter {
    fn default() -> Self {
        Self {
            energy: 100.0,
            fire_cooldown: 0.0,
            recharge_remaining: 0.0,
        }
    }
}

#[derive(Resource, Default)]
struct CombatFeedback {
    message: String,
    remaining: f32,
}

#[derive(Resource)]
struct PulseAssets {
    projectile_mesh: Handle<Mesh>,
    projectile_material: Handle<StandardMaterial>,
    impact_mesh: Handle<Mesh>,
    impact_material: Handle<StandardMaterial>,
}

#[derive(Resource)]
struct TargetAssets {
    mesh: Handle<Mesh>,
    material: Handle<StandardMaterial>,
}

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

fn setup_arena(
    mut commands: Commands,
    mut meshes: ResMut<Assets<Mesh>>,
    mut materials: ResMut<Assets<StandardMaterial>>,
) {
    // The camera is shared by the menu backdrop and training scene.
    let camera = commands
        .spawn((
            Name::new("CSMobile first-person camera"),
            PlayerCamera,
            PlayerMotion::default(),
            Camera3d::default(),
            Transform::from_xyz(0.0, 1.7, 9.0),
        ))
        .id();

    // A compact, stylized energy projector is attached to the camera. It is
    // deliberately a fictional arcade device rather than a realistic firearm.
    let emitter_shell = meshes.add(Cuboid::new(0.20, 0.15, 0.38));
    let emitter_core = meshes.add(Cuboid::new(0.12, 0.055, 0.16));
    let emitter_lens = meshes.add(Sphere::new(0.075).mesh().uv(16, 12));
    let emitter_material = materials.add(StandardMaterial {
        base_color: Color::srgb(0.075, 0.12, 0.15),
        metallic: 0.72,
        perceptual_roughness: 0.3,
        ..default()
    });
    let emitter_trim = materials.add(StandardMaterial {
        base_color: Color::srgb(0.08, 0.65, 0.62),
        emissive: LinearRgba::rgb(0.04, 0.55, 0.5),
        metallic: 0.35,
        ..default()
    });
    let emitter_lens_material = materials.add(StandardMaterial {
        base_color: Color::srgb(0.12, 0.85, 0.95),
        emissive: LinearRgba::rgb(0.1, 1.6, 2.0),
        metallic: 0.1,
        perceptual_roughness: 0.12,
        ..default()
    });

    commands.entity(camera).with_children(|parent| {
        parent.spawn((
            Name::new("Pulse emitter shell"),
            Mesh3d(emitter_shell.clone()),
            MeshMaterial3d(emitter_material.clone()),
            Transform::from_xyz(0.36, -0.29, -0.63).with_rotation(Quat::from_rotation_x(-0.08)),
        ));
        parent.spawn((
            Name::new("Pulse emitter energy rail"),
            Mesh3d(emitter_core.clone()),
            MeshMaterial3d(emitter_trim.clone()),
            Transform::from_xyz(0.36, -0.205, -0.63),
        ));
        parent.spawn((
            Name::new("Pulse emitter lens"),
            Mesh3d(emitter_lens.clone()),
            MeshMaterial3d(emitter_lens_material.clone()),
            Transform::from_xyz(0.36, -0.285, -0.84),
        ));
    });

    let projectile_mesh = meshes.add(Sphere::new(0.105).mesh().uv(16, 12));
    let projectile_material = materials.add(StandardMaterial {
        base_color: Color::srgb(0.08, 0.8, 1.0),
        emissive: LinearRgba::rgb(0.2, 1.7, 2.4),
        metallic: 0.05,
        perceptual_roughness: 0.12,
        ..default()
    });
    let impact_mesh = meshes.add(Sphere::new(0.18).mesh().uv(16, 12));
    let impact_material = materials.add(StandardMaterial {
        base_color: Color::srgb(0.22, 0.95, 0.88),
        emissive: LinearRgba::rgb(0.5, 2.0, 1.5),
        alpha_mode: AlphaMode::Add,
        ..default()
    });
    commands.insert_resource(PulseAssets {
        projectile_mesh,
        projectile_material,
        impact_mesh,
        impact_material,
    });

    let floor = Color::srgb(0.105, 0.145, 0.165);
    let walls = Color::srgb(0.045, 0.085, 0.105);
    let cover = Color::srgb(0.12, 0.19, 0.21);
    let trim = Color::srgb(0.16, 0.34, 0.34);

    spawn_box(
        &mut commands,
        &mut meshes,
        &mut materials,
        Vec3::new(0.0, -0.15, 0.0),
        Vec3::new(26.0, 0.3, 26.0),
        floor,
    );

    spawn_box(
        &mut commands,
        &mut meshes,
        &mut materials,
        Vec3::new(0.0, 3.0, -12.7),
        Vec3::new(25.4, 6.0, 0.35),
        walls,
    );
    spawn_box(
        &mut commands,
        &mut meshes,
        &mut materials,
        Vec3::new(0.0, 3.0, 12.7),
        Vec3::new(25.4, 6.0, 0.35),
        walls,
    );
    spawn_box(
        &mut commands,
        &mut meshes,
        &mut materials,
        Vec3::new(-12.7, 3.0, 0.0),
        Vec3::new(0.35, 6.0, 25.4),
        walls,
    );
    spawn_box(
        &mut commands,
        &mut meshes,
        &mut materials,
        Vec3::new(12.7, 3.0, 0.0),
        Vec3::new(0.35, 6.0, 25.4),
        walls,
    );

    // Low cover keeps the arena from looking like an empty box.
    for (x, z, width, depth) in [
        (-7.0, -2.0, 1.6, 1.4),
        (-3.5, 3.2, 1.8, 1.4),
        (3.5, 3.2, 1.8, 1.4),
        (7.0, -2.0, 1.6, 1.4),
        (-6.0, 7.0, 1.5, 1.5),
        (6.0, 7.0, 1.5, 1.5),
    ] {
        spawn_box(
            &mut commands,
            &mut meshes,
            &mut materials,
            Vec3::new(x, 0.7, z),
            Vec3::new(width, 1.4, depth),
            cover,
        );
    }

    // Teal floor grid and perimeter strips.
    for coordinate in [-10.0, -5.0, 0.0, 5.0, 10.0] {
        spawn_box(
            &mut commands,
            &mut meshes,
            &mut materials,
            Vec3::new(coordinate, 0.025, 0.0),
            Vec3::new(0.025, 0.025, 21.0),
            trim,
        );
        spawn_box(
            &mut commands,
            &mut meshes,
            &mut materials,
            Vec3::new(0.0, 0.026, coordinate),
            Vec3::new(21.0, 0.025, 0.025),
            trim,
        );
    }

    // Keep shared target assets so a fresh session can respawn the range.
    let target_assets = TargetAssets {
        mesh: meshes.add(Sphere::new(0.38).mesh().uv(24, 16)),
        material: materials.add(StandardMaterial {
            base_color: Color::srgb(0.14, 0.82, 0.78),
            emissive: LinearRgba::rgb(0.05, 0.38, 0.34),
            metallic: 0.45,
            perceptual_roughness: 0.26,
            ..default()
        }),
    };
    commands.insert_resource(TargetAssets {
        mesh: target_assets.mesh.clone(),
        material: target_assets.material.clone(),
    });
    spawn_training_targets(&mut commands, &target_assets);

    commands.spawn((
        DirectionalLight {
            illuminance: 11_000.0,
            shadow_maps_enabled: true,
            ..default()
        },
        Transform::from_rotation(Quat::from_euler(EulerRot::XYZ, -0.85, -0.55, 0.0)),
    ));

    commands.insert_resource(GlobalAmbientLight {
        color: Color::srgb(0.48, 0.62, 0.68),
        brightness: 260.0,
        ..default()
    });
}

fn spawn_training_targets(commands: &mut Commands, assets: &TargetAssets) {
    // Twenty-one harmless floating drones support the 5 + 7 + 9 round goals.
    let positions = [
        Vec3::new(0.0, 1.7, 0.0),
        Vec3::new(-5.0, 1.8, -1.0),
        Vec3::new(5.0, 1.8, -1.0),
        Vec3::new(-8.0, 2.0, -6.0),
        Vec3::new(8.0, 2.0, -6.0),
        Vec3::new(-2.0, 2.0, -7.0),
        Vec3::new(2.0, 2.0, -7.0),
        Vec3::new(-9.0, 2.1, 1.0),
        Vec3::new(9.0, 2.1, 1.0),
        Vec3::new(-4.0, 1.8, 7.0),
        Vec3::new(4.0, 1.8, 7.0),
        Vec3::new(0.0, 2.2, 9.0),
        Vec3::new(-10.0, 2.0, -10.0),
        Vec3::new(10.0, 2.0, -10.0),
        Vec3::new(-10.0, 2.0, 9.0),
        Vec3::new(10.0, 2.0, 9.0),
        Vec3::new(-1.0, 2.0, 4.0),
        Vec3::new(1.0, 2.0, 4.0),
        Vec3::new(-7.0, 2.0, 5.0),
        Vec3::new(7.0, 2.0, 5.0),
        Vec3::new(0.0, 2.0, -10.0),
    ];

    for (index, position) in positions.into_iter().enumerate() {
        commands.spawn((
            Name::new(format!("Training drone {index:02}")),
            ScanTarget,
            Mesh3d(assets.mesh.clone()),
            MeshMaterial3d(assets.material.clone()),
            Transform::from_translation(position),
            TargetMotion {
                base_y: position.y,
                phase: index as f32 * 0.7,
            },
        ));
    }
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

fn apply_session_command(
    mut command: ResMut<SessionCommand>,
    mut state: ResMut<ActiveSession>,
    mut emitter: ResMut<PulseEmitter>,
    mut feedback: ResMut<CombatFeedback>,
    mut commands: Commands,
    targets: Query<Entity, With<ScanTarget>>,
    target_assets: Res<TargetAssets>,
    pulses: Query<Entity, With<PulseProjectile>>,
    impacts: Query<Entity, With<PulseImpact>>,
) {
    if !command.start_requested {
        return;
    }

    for entity in &targets {
        commands.entity(entity).despawn();
    }
    for entity in &pulses {
        commands.entity(entity).despawn();
    }
    for entity in &impacts {
        commands.entity(entity).despawn();
    }
    spawn_training_targets(&mut commands, &target_assets);

    state.session = TrainingSession::default();
    state.session.start();
    state.last_state = state.session.state();
    emitter.energy = 100.0;
    emitter.fire_cooldown = 0.0;
    emitter.recharge_remaining = 0.0;
    feedback.message.clear();
    feedback.remaining = 0.0;
    command.start_requested = false;
    info!("CSMobile training session started.");
}

fn collect_touch_controls(
    touches: Res<Touches>,
    windows: Query<&Window, With<PrimaryWindow>>,
    mut controls: ResMut<TouchControls>,
) {
    controls.movement = Vec2::ZERO;
    controls.look_delta = Vec2::ZERO;

    let Ok(window) = windows.single() else {
        return;
    };
    let width = window.width();

    for touch in touches.iter() {
        let start = touch.start_position();

        if start.x < width * 0.46 {
            let offset = touch.position() - start;
            let stick = Vec2::new(offset.x, -offset.y) / TOUCH_STICK_RADIUS;
            controls.movement += stick.clamp_length_max(1.0);
        } else if start.x > width * 0.54 {
            controls.look_delta += touch.delta();
        }
    }

    controls.movement = controls.movement.clamp_length_max(1.0);
}

fn look_player(
    screen: Res<GameScreen>,
    settings: Res<GameSettings>,
    time: Res<Time>,
    keyboard: Res<ButtonInput<KeyCode>>,
    mouse_motion: Res<AccumulatedMouseMotion>,
    controls: Res<TouchControls>,
    mut players: Query<(&mut Transform, &mut PlayerMotion), With<PlayerCamera>>,
) {
    if *screen != GameScreen::Playing {
        return;
    }

    let dt = time.delta_secs();
    let arrow_x = (if keyboard.pressed(KeyCode::ArrowRight) {
        1.0
    } else {
        0.0
    }) - (if keyboard.pressed(KeyCode::ArrowLeft) {
        1.0
    } else {
        0.0
    });
    let arrow_y = (if keyboard.pressed(KeyCode::ArrowDown) {
        1.0
    } else {
        0.0
    }) - (if keyboard.pressed(KeyCode::ArrowUp) {
        1.0
    } else {
        0.0
    });

    let keyboard_look = Vec2::new(arrow_x, arrow_y) * (360.0 * dt);
    let look_delta = mouse_motion.delta + controls.look_delta + keyboard_look;

    for (mut transform, mut motion) in &mut players {
        motion.yaw -= look_delta.x * settings.look_sensitivity;
        motion.pitch = (motion.pitch - look_delta.y * settings.look_sensitivity).clamp(-1.48, 1.48);

        transform.rotation =
            Quat::from_rotation_y(motion.yaw) * Quat::from_rotation_x(motion.pitch);
    }
}

fn move_player(
    screen: Res<GameScreen>,
    time: Res<Time>,
    keyboard: Res<ButtonInput<KeyCode>>,
    controls: Res<TouchControls>,
    mut players: Query<(&mut Transform, &mut PlayerMotion), With<PlayerCamera>>,
) {
    if *screen != GameScreen::Playing {
        return;
    }

    let dt = time.delta_secs().min(0.05);

    let mut input = Vec2::ZERO;
    if keyboard.pressed(KeyCode::KeyW) {
        input.y += 1.0;
    }
    if keyboard.pressed(KeyCode::KeyS) {
        input.y -= 1.0;
    }
    if keyboard.pressed(KeyCode::KeyD) {
        input.x += 1.0;
    }
    if keyboard.pressed(KeyCode::KeyA) {
        input.x -= 1.0;
    }

    input += controls.movement;
    input = input.clamp_length_max(1.0);

    let sprinting = keyboard.pressed(KeyCode::ShiftLeft) || keyboard.pressed(KeyCode::ShiftRight);
    let max_speed = if sprinting { 7.2 } else { 5.0 };

    for (mut transform, mut motion) in &mut players {
        let forward = Vec3::new(-motion.yaw.sin(), 0.0, -motion.yaw.cos());
        let right = Vec3::new(motion.yaw.cos(), 0.0, -motion.yaw.sin());
        let direction = (right * input.x + forward * input.y).normalize_or_zero();
        let desired_velocity = direction * max_speed;

        // Smooth acceleration and braking instead of instantly changing speed.
        let response = 1.0 - (-13.0 * dt).exp();
        motion.velocity.x += (desired_velocity.x - motion.velocity.x) * response;
        motion.velocity.z += (desired_velocity.z - motion.velocity.z) * response;

        transform.translation += motion.velocity * dt;
        transform.translation.x = transform.translation.x.clamp(-ARENA_LIMIT, ARENA_LIMIT);
        transform.translation.z = transform.translation.z.clamp(-ARENA_LIMIT, ARENA_LIMIT);
        transform.translation.y = 1.7;
    }
}

fn fire_pulses(
    screen: Res<GameScreen>,
    time: Res<Time>,
    mouse: Res<ButtonInput<MouseButton>>,
    keyboard: Res<ButtonInput<KeyCode>>,
    mut fire_control: ResMut<PulseFireControl>,
    mut emitter: ResMut<PulseEmitter>,
    players: Query<&Transform, With<PlayerCamera>>,
    mut commands: Commands,
    assets: Res<PulseAssets>,
    mut state: ResMut<ActiveSession>,
    mut feedback: ResMut<CombatFeedback>,
) {
    let dt = time.delta_secs();
    emitter.fire_cooldown = (emitter.fire_cooldown - dt).max(0.0);

    if emitter.recharge_remaining > 0.0 {
        emitter.recharge_remaining = (emitter.recharge_remaining - dt).max(0.0);
        if emitter.recharge_remaining == 0.0 {
            emitter.energy = 100.0;
            feedback.message = "ИЗЛУЧАТЕЛЬ ГОТОВ".to_owned();
            feedback.remaining = 1.0;
        }
    }

    if *screen != GameScreen::Playing {
        fire_control.requested = false;
        fire_control.recharge_requested = false;
        return;
    }

    let recharge_requested = std::mem::take(&mut fire_control.recharge_requested);
    if (keyboard.just_pressed(KeyCode::KeyR) || recharge_requested)
        && emitter.recharge_remaining <= 0.0
        && emitter.energy < 99.9
    {
        emitter.recharge_remaining = EMITTER_RECHARGE_TIME;
        feedback.message = "ЗАРЯДКА ЭНЕРГИИ...".to_owned();
        feedback.remaining = EMITTER_RECHARGE_TIME;
        return;
    }

    let touch_requested = std::mem::take(&mut fire_control.requested);
    let requested = mouse.pressed(MouseButton::Left) || touch_requested;

    if !requested || emitter.fire_cooldown > 0.0 || emitter.recharge_remaining > 0.0 {
        return;
    }

    if state.session.state() != SessionState::Active {
        return;
    }

    if emitter.energy < PULSE_ENERGY_COST {
        feedback.message = "НЕТ ЭНЕРГИИ — НАЖМИ R".to_owned();
        feedback.remaining = 0.8;
        return;
    }

    let Some(player) = players.iter().next() else {
        return;
    };

    let forward = (player.rotation * Vec3::NEG_Z).normalize_or_zero();
    let right = (player.rotation * Vec3::X).normalize_or_zero();
    let origin = player.translation + forward * 0.56 + right * 0.26 - Vec3::Y * 0.13;

    emitter.energy = (emitter.energy - PULSE_ENERGY_COST).max(0.0);
    emitter.fire_cooldown = PULSE_FIRE_INTERVAL;
    state.session.record_scan();

    commands.spawn((
        Name::new("Arcade energy pulse"),
        Mesh3d(assets.projectile_mesh.clone()),
        MeshMaterial3d(assets.projectile_material.clone()),
        Transform::from_translation(origin),
        PulseProjectile {
            velocity: forward * PULSE_SPEED,
            remaining: PULSE_LIFETIME,
        },
    ));

    feedback.message = "ИМПУЛЬС ВЫПУЩЕН".to_owned();
    feedback.remaining = 0.35;
}

fn move_pulses(
    screen: Res<GameScreen>,
    time: Res<Time>,
    mut commands: Commands,
    mut pulses: Query<(Entity, &mut Transform, &mut PulseProjectile)>,
    targets: Query<
        (Entity, &Transform),
        (With<ScanTarget>, Without<PulseProjectile>),
    >,
    assets: Res<PulseAssets>,
    mut state: ResMut<ActiveSession>,
    mut feedback: ResMut<CombatFeedback>,
) {
    if *screen != GameScreen::Playing {
        return;
    }

    let dt = time.delta_secs().min(0.05);
    let mut claimed_targets = std::collections::HashSet::new();
    if state.session.state() != SessionState::Active {
        for (entity, _, _) in &pulses {
            commands.entity(entity).despawn();
        }
        return;
    }

    for (pulse_entity, mut transform, mut pulse) in &mut pulses {
        let next_position = transform.translation + pulse.velocity * dt;
        pulse.remaining -= dt;

        let segment = next_position - transform.translation;
        let segment_length_sq = segment.length_squared();
        let hit = targets
            .iter()
            .filter(|(entity, _)| !claimed_targets.contains(entity))
            .filter_map(|(entity, target)| {
                let along = if segment_length_sq > f32::EPSILON {
                    ((target.translation - transform.translation).dot(segment) / segment_length_sq)
                        .clamp(0.0, 1.0)
                } else {
                    0.0
                };
                let closest = transform.translation + segment * along;
                let distance = closest.distance(target.translation);
                (distance <= PULSE_HIT_RADIUS).then_some((entity, target.translation, distance))
            })
            .min_by(|left, right| left.2.total_cmp(&right.2));

        if let Some((target_entity, target_position, _)) = hit {
            claimed_targets.insert(target_entity);
            let points = state.session.record_tag();

            commands.entity(target_entity).despawn();
            commands.entity(pulse_entity).despawn();
            commands.spawn((
                Name::new("Pulse impact flash"),
                Mesh3d(assets.impact_mesh.clone()),
                MeshMaterial3d(assets.impact_material.clone()),
                Transform::from_translation(target_position),
                PulseImpact { remaining: 0.22 },
            ));

            feedback.message = format!("ЦЕЛЬ ПОРАЖЕНА  +{points}");
            feedback.remaining = 0.9;
        } else if pulse.remaining <= 0.0 {
            commands.entity(pulse_entity).despawn();
            feedback.message = "ИМПУЛЬС НЕ ПОПАЛ".to_owned();
            feedback.remaining = 0.45;
        } else {
            transform.translation = next_position;
        }
    }
}

fn animate_impacts(
    time: Res<Time>,
    mut commands: Commands,
    mut impacts: Query<(Entity, &mut Transform, &mut PulseImpact)>,
) {
    let dt = time.delta_secs();
    for (entity, mut transform, mut impact) in &mut impacts {
        impact.remaining -= dt;
        let progress = (1.0 - impact.remaining.max(0.0) / 0.22).clamp(0.0, 1.0);
        transform.scale = Vec3::splat(0.7 + progress * 2.2);
        if impact.remaining <= 0.0 {
            commands.entity(entity).despawn();
        }
    }
}

fn tick_session(
    time: Res<Time>,
    mut game_screen: ResMut<GameScreen>,
    mut state: ResMut<ActiveSession>,
) {
    if *game_screen != GameScreen::Playing {
        return;
    }

    let snapshot = state.session.update(time.delta_secs());
    if snapshot.state != state.last_state {
        info!(
            "Session state: {:?} | round {}/{} | score {}",
            snapshot.state, snapshot.round_number, snapshot.round_count, snapshot.score
        );
        state.last_state = snapshot.state;
    }

    if matches!(snapshot.state, SessionState::Won | SessionState::Failed) {
        *game_screen = GameScreen::Results;
    }
}

fn update_hud(
    time: Res<Time>,
    screen: Res<GameScreen>,
    state: Res<ActiveSession>,
    emitter: Res<PulseEmitter>,
    mut feedback: ResMut<CombatFeedback>,
    mut hud: Query<
        &mut Text,
        (
            With<HudReadout>,
            Without<ResultsReadout>,
            Without<WeaponReadout>,
            Without<CombatFeedbackReadout>,
            Without<SettingsLabel>,
        ),
    >,
    mut results: Query<
        &mut Text,
        (
            With<ResultsReadout>,
            Without<HudReadout>,
            Without<WeaponReadout>,
            Without<CombatFeedbackReadout>,
            Without<SettingsLabel>,
        ),
    >,
    mut weapon: Query<
        &mut Text,
        (
            With<WeaponReadout>,
            Without<HudReadout>,
            Without<ResultsReadout>,
            Without<CombatFeedbackReadout>,
            Without<SettingsLabel>,
        ),
    >,
    mut combat: Query<
        &mut Text,
        (
            With<CombatFeedbackReadout>,
            Without<HudReadout>,
            Without<ResultsReadout>,
            Without<WeaponReadout>,
            Without<SettingsLabel>,
        ),
    >,
) {
    let snapshot = state.session.snapshot();
    feedback.remaining = (feedback.remaining - time.delta_secs()).max(0.0);

    if *screen == GameScreen::Playing {
        let remaining = snapshot.time_left.ceil() as u32;
        for mut text in &mut hud {
            text.0 = format!(
                "РАУНД {}/{}  •  ЦЕЛИ {}/{}  •  ВРЕМЯ {}  •  ОЧКИ {}  •  КОМБО x{}",
                snapshot.round_number,
                snapshot.round_count,
                snapshot.tags_in_round,
                snapshot.round_goal,
                remaining,
                snapshot.score,
                snapshot.combo,
            );
        }
    } else if *screen == GameScreen::Results {
        for mut text in &mut results {
            text.0 = format!(
                "РЕЗУЛЬТАТ: {}\nОЧКИ: {}\nПОПАДАНИЯ: {}\nИМПУЛЬСЫ: {}\nТОЧНОСТЬ: {:.1}%\nКОМБО: x{}",
                if snapshot.state == SessionState::Won {
                    "ТРЕНИРОВКА ПРОЙДЕНА"
                } else {
                    "ВРЕМЯ ЗАКОНЧИЛОСЬ"
                },
                snapshot.score,
                snapshot.tags,
                snapshot.scans,
                snapshot.accuracy,
                snapshot.combo,
            );
        }
    }

    let energy_text = if emitter.recharge_remaining > 0.0 {
        format!("ЗАРЯДКА {:.1} С", emitter.recharge_remaining)
    } else {
        format!("ЭНЕРГИЯ {:.0}%  •  R — ЗАРЯДИТЬ", emitter.energy)
    };
    for mut text in &mut weapon {
        text.0.clone_from(&energy_text);
    }

    let feedback_text = if feedback.remaining > 0.0 {
        feedback.message.clone()
    } else {
        "НАВЕДИСЬ НА ДРОН И НАЖМИ PULSE".to_owned()
    };
    for mut text in &mut combat {
        text.0.clone_from(&feedback_text);
    }
}

fn animate_targets(
    screen: Res<GameScreen>,
    time: Res<Time>,
    mut targets: Query<(&mut Transform, &TargetMotion), With<ScanTarget>>,
) {
    if *screen != GameScreen::Playing && *screen != GameScreen::MainMenu {
        return;
    }

    let t = time.elapsed_secs();
    for (mut transform, motion) in &mut targets {
        let phase = t * 1.4 + motion.phase;
        transform.translation.y = motion.base_y + phase.sin() * 0.16;
        transform.rotate_y(0.35 * time.delta_secs());
    }
}
