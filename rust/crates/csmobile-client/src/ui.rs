use bevy::{
    picking::hover::Hovered,
    prelude::*,
    ui::Pressed,
    ui_widgets::{Activate, Button as UiButton, observe},
    window::{CursorGrabMode, CursorOptions, PrimaryWindow},
};

#[derive(Resource, Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum GameScreen {
    #[default]
    MainMenu,
    Settings,
    Help,
    Playing,
    Paused,
    Results,
}

#[derive(Resource, Debug)]
pub struct GameSettings {
    /// Mouse/touch look sensitivity in radians per input pixel.
    pub look_sensitivity: f32,
}

impl Default for GameSettings {
    fn default() -> Self {
        Self {
            look_sensitivity: 0.0024,
        }
    }
}

#[derive(Resource, Default)]
pub struct SessionCommand {
    pub start_requested: bool,
}

#[derive(Resource, Default)]
pub struct PulseFireControl {
    pub requested: bool,
    pub recharge_requested: bool,
}

#[derive(Component, Clone, Copy)]
enum UiLayer {
    MainMenu,
    Settings,
    Help,
    Hud,
    Pause,
    Results,
}

#[derive(Component)]
pub struct HudReadout;

#[derive(Component)]
pub struct ResultsReadout;

#[derive(Component)]
pub struct WeaponReadout;

#[derive(Component)]
pub struct CombatFeedbackReadout;

#[derive(Component)]
struct SettingsLabel;

#[derive(Component)]
struct PrimaryActionButton;

const BG: Color = Color::srgb(0.025, 0.039, 0.052);
const PANEL: Color = Color::srgb(0.047, 0.067, 0.082);
const PANEL_LIGHT: Color = Color::srgb(0.075, 0.103, 0.12);
const ACCENT: Color = Color::srgb(0.23, 0.84, 0.78);
const TEXT: Color = Color::srgb(0.92, 0.96, 0.96);
const MUTED: Color = Color::srgb(0.58, 0.68, 0.70);

pub struct GameUiPlugin;

impl Plugin for GameUiPlugin {
    fn build(&self, app: &mut App) {
        app.init_resource::<GameScreen>()
            .init_resource::<GameSettings>()
            .init_resource::<SessionCommand>()
            .init_resource::<PulseFireControl>()
            .add_systems(Startup, setup_ui)
            .add_systems(
                Update,
                (
                    sync_screen_visibility,
                    handle_escape,
                    style_buttons,
                    update_sensitivity_label,
                ),
            );
    }
}

fn setup_ui(mut commands: Commands) {
    commands.spawn((
        Camera2d,
        Camera {
            order: 1,
            clear_color: ClearColorConfig::None,
            ..default()
        },
    ));

    spawn_main_menu(&mut commands);
    spawn_settings(&mut commands);
    spawn_help(&mut commands);
    spawn_hud(&mut commands);
    spawn_pause(&mut commands);
    spawn_results(&mut commands);
}

fn spawn_main_menu(commands: &mut Commands) {
    let root = commands
        .spawn((
            UiLayer::MainMenu,
            Node {
                width: percent(100),
                height: percent(100),
                padding: UiRect::axes(px(58), px(30)),
                flex_direction: FlexDirection::Column,
                justify_content: JustifyContent::SpaceBetween,
                ..default()
            },
            BackgroundColor(BG),
        ))
        .id();

    commands.entity(root).with_children(|parent| {
        parent.spawn((
            Node {
                width: percent(100),
                height: px(72),
                flex_direction: FlexDirection::Row,
                align_items: AlignItems::Center,
                justify_content: JustifyContent::SpaceBetween,
                border: UiRect::bottom(px(1)),
                padding: UiRect::bottom(px(18)),
                ..default()
            },
            BorderColor::all(Color::srgb(0.15, 0.22, 0.25)),
            children![
                (
                    Node {
                        flex_direction: FlexDirection::Row,
                        align_items: AlignItems::Center,
                        column_gap: px(12),
                        ..default()
                    },
                    children![
                        (
                            Text::new("CS"),
                            TextFont {
                                font_size: FontSize::Px(36.0),
                                ..default()
                            },
                            TextColor(ACCENT),
                        ),
                        (
                            Text::new("MOBILE"),
                            TextFont {
                                font_size: FontSize::Px(30.0),
                                ..default()
                            },
                            TextColor(TEXT),
                        ),
                        (
                            Text::new("RUST EDITION"),
                            TextFont {
                                font_size: FontSize::Px(12.0),
                                ..default()
                            },
                            TextColor(MUTED),
                        ),
                    ],
                ),
                (
                    Text::new("DTGE 0.5  /  BEVY 0.20"),
                    TextFont {
                        font_size: FontSize::Px(13.0),
                        ..default()
                    },
                    TextColor(MUTED),
                ),
            ],
        ));

        parent.spawn((
            Node {
                width: percent(100),
                flex_grow: 1.0,
                flex_direction: FlexDirection::Row,
                align_items: AlignItems::Center,
                justify_content: JustifyContent::SpaceBetween,
                column_gap: px(48),
                padding: UiRect::vertical(px(36)),
                ..default()
            },
            children![
                (
                    Node {
                        width: percent(58),
                        flex_direction: FlexDirection::Column,
                        justify_content: JustifyContent::Center,
                        row_gap: px(15),
                        ..default()
                    },
                    children![
                        (
                            Text::new("NATIVE TACTICAL EXPERIENCE"),
                            TextFont {
                                font_size: FontSize::Px(14.0),
                                ..default()
                            },
                            TextColor(ACCENT),
                        ),
                        (
                            Text::new("ТВОЯ АРЕНА.\nТВОЙ ТЕМП."),
                            TextFont {
                                font_size: FontSize::Px(64.0),
                                ..default()
                            },
                            TextColor(TEXT),
                        ),
                        (
                            Text::new(
                                "Выходи на тренировочный полигон, наводись на летающие мишени и поражай их энергетическими импульсами.\n\nНативная версия CSMobile на Rust и Bevy.",
                            ),
                            TextFont {
                                font_size: FontSize::Px(18.0),
                                ..default()
                            },
                            TextColor(MUTED),
                        ),
                        (
                            Node {
                                flex_direction: FlexDirection::Column,
                                width: px(350),
                                margin: UiRect::top(px(18)),
                                row_gap: px(12),
                                ..default()
                            },
                            children![
                                (action_button("НАЧАТЬ ТРЕНИРОВКУ"), observe(start_game)),
                                (secondary_button("НАСТРОЙКИ"), observe(open_settings)),
                                (secondary_button("УПРАВЛЕНИЕ"), observe(open_help)),
                            ],
                        ),
                    ],
                ),
                (
                    Node {
                        width: percent(36),
                        min_width: px(260),
                        padding: UiRect::all(px(28)),
                        flex_direction: FlexDirection::Column,
                        justify_content: JustifyContent::SpaceBetween,
                        row_gap: px(22),
                        border: UiRect::all(px(1)),
                        ..default()
                    },
                    BackgroundColor(PANEL),
                    BorderColor::all(Color::srgb(0.16, 0.28, 0.30)),
                    children![
                        (
                            Text::new("TRAINING FACILITY  /  001"),
                            TextFont {
                                font_size: FontSize::Px(12.0),
                                ..default()
                            },
                            TextColor(ACCENT),
                        ),
                        (
                            Text::new("ПОЛИГОН\nСИСТЕМНЫХ ТЕСТОВ"),
                            TextFont {
                                font_size: FontSize::Px(26.0),
                                ..default()
                            },
                            TextColor(TEXT),
                        ),
                        (
                            Text::new(
                                "РЕЖИМ\nТри раунда\n\nОБОРУДОВАНИЕ\nЭнергетический импульсный излучатель\n\nЦЕЛИ\nЛетающие тренировочные дроны",
                            ),
                            TextFont {
                                font_size: FontSize::Px(15.0),
                                ..default()
                            },
                            TextColor(MUTED),
                        ),
                        (
                            Text::new("SYSTEM STATUS  //  READY"),
                            TextFont {
                                font_size: FontSize::Px(12.0),
                                ..default()
                            },
                            TextColor(ACCENT),
                        ),
                    ],
                ),
            ],
        ));

        parent.spawn((
            Node {
                width: percent(100),
                height: px(36),
                flex_direction: FlexDirection::Row,
                align_items: AlignItems::Center,
                justify_content: JustifyContent::SpaceBetween,
                border: UiRect::top(px(1)),
                padding: UiRect::top(px(12)),
                ..default()
            },
            BorderColor::all(Color::srgb(0.15, 0.22, 0.25)),
            children![
                (
                    Text::new("CSMOBILE  /  INDEPENDENT COMMUNITY PROJECT"),
                    TextFont {
                        font_size: FontSize::Px(11.0),
                        ..default()
                    },
                    TextColor(MUTED),
                ),
                (
                    Text::new("WINDOWS  •  ANDROID TARGET"),
                    TextFont {
                        font_size: FontSize::Px(11.0),
                        ..default()
                    },
                    TextColor(MUTED),
                ),
            ],
        ));
    });
}

fn spawn_settings(commands: &mut Commands) {
    let root = commands
        .spawn((
            UiLayer::Settings,
            Node {
                width: percent(100),
                height: percent(100),
                align_items: AlignItems::Center,
                justify_content: JustifyContent::Center,
                ..default()
            },
            BackgroundColor(Color::srgba(0.012, 0.02, 0.028, 0.96)),
            Visibility::Hidden,
        ))
        .id();

    commands.entity(root).with_children(|parent| {
        parent.spawn((
            Node {
                width: px(590),
                max_width: percent(92),
                padding: UiRect::all(px(36)),
                flex_direction: FlexDirection::Column,
                row_gap: px(18),
                border: UiRect::all(px(1)),
                ..default()
            },
            BackgroundColor(PANEL),
            BorderColor::all(Color::srgb(0.16, 0.28, 0.30)),
            children![
                (
                    Text::new("ПАРАМЕТРЫ"),
                    TextFont {
                        font_size: FontSize::Px(36.0),
                        ..default()
                    },
                    TextColor(TEXT),
                ),
                (
                    Text::new("Настрой чувствительность обзора."),
                    TextFont {
                        font_size: FontSize::Px(16.0),
                        ..default()
                    },
                    TextColor(MUTED),
                ),
                (
                    Text::new("ЧУВСТВИТЕЛЬНОСТЬ МЫШИ / СЕНСОРА"),
                    TextFont {
                        font_size: FontSize::Px(14.0),
                        ..default()
                    },
                    TextColor(ACCENT),
                ),
                (
                    Text::new("0.0024"),
                    SettingsLabel,
                    TextFont {
                        font_size: FontSize::Px(25.0),
                        ..default()
                    },
                    TextColor(TEXT),
                ),
                (
                    Node {
                        flex_direction: FlexDirection::Row,
                        column_gap: px(12),
                        ..default()
                    },
                    children![
                        (secondary_button("−  МЕНЬШЕ"), observe(decrease_sensitivity)),
                        (secondary_button("+  БОЛЬШЕ"), observe(increase_sensitivity)),
                    ],
                ),
                (
                    Text::new(
                        "Мышь: удерживай левую кнопку, чтобы выпускать импульсы; R запускает зарядку. На телефоне используй левый стик, правую область обзора и кнопки PULSE / RECHARGE.",
                    ),
                    TextFont {
                        font_size: FontSize::Px(14.0),
                        ..default()
                    },
                    TextColor(MUTED),
                ),
                (action_button("НАЗАД"), observe(back_to_menu)),
            ],
        ));
    });
}

fn spawn_help(commands: &mut Commands) {
    let root = commands
        .spawn((
            UiLayer::Help,
            Node {
                width: percent(100),
                height: percent(100),
                align_items: AlignItems::Center,
                justify_content: JustifyContent::Center,
                ..default()
            },
            BackgroundColor(Color::srgba(0.012, 0.02, 0.028, 0.97)),
            Visibility::Hidden,
        ))
        .id();

    commands.entity(root).with_children(|parent| {
        parent.spawn((
            Node {
                width: px(650),
                max_width: percent(92),
                padding: UiRect::all(px(36)),
                flex_direction: FlexDirection::Column,
                row_gap: px(18),
                border: UiRect::all(px(1)),
                ..default()
            },
            BackgroundColor(PANEL),
            BorderColor::all(Color::srgb(0.16, 0.28, 0.30)),
            children![
                (
                    Text::new("УПРАВЛЕНИЕ"),
                    TextFont {
                        font_size: FontSize::Px(36.0),
                        ..default()
                    },
                    TextColor(TEXT),
                ),
                (
                    Text::new(
                        "ПК\nW A S D     Перемещение\nМышь             Обзор\nЛКМ               Энергетический импульс\nR                    Зарядить излучатель\nShift               Ускорение\nEscape            Пауза\n\nСЕНСОРНЫЙ ЭКРАН\nЛевая сторона — виртуальный стик движения.\nПравая сторона — свайп для обзора.\nPULSE, RECHARGE и PAUSE — игровые действия.",
                    ),
                    TextFont {
                        font_size: FontSize::Px(17.0),
                        ..default()
                    },
                    TextColor(MUTED),
                ),
                (action_button("НАЗАД"), observe(back_to_menu)),
            ],
        ));
    });
}

fn spawn_hud(commands: &mut Commands) {
    let root = commands
        .spawn((
            UiLayer::Hud,
            Node {
                width: percent(100),
                height: percent(100),
                padding: UiRect::all(px(24)),
                flex_direction: FlexDirection::Column,
                justify_content: JustifyContent::SpaceBetween,
                ..default()
            },
            Visibility::Hidden,
        ))
        .id();

    commands.entity(root).with_children(|parent| {
        parent.spawn((
            Node {
                width: percent(100),
                flex_direction: FlexDirection::Row,
                justify_content: JustifyContent::SpaceBetween,
                align_items: AlignItems::Start,
                ..default()
            },
            children![
                (
                    Node {
                        padding: UiRect::all(px(16)),
                        flex_direction: FlexDirection::Column,
                        row_gap: px(5),
                        ..default()
                    },
                    BackgroundColor(Color::srgba(0.02, 0.04, 0.05, 0.82)),
                    children![
                        (
                            Text::new("CSMOBILE  /  TRAINING RANGE"),
                            TextFont {
                                font_size: FontSize::Px(12.0),
                                ..default()
                            },
                            TextColor(ACCENT),
                        ),
                        (
                            Text::new("РАУНД 1/3  •  ЦЕЛИ 0/5  •  ВРЕМЯ 45"),
                            HudReadout,
                            TextFont {
                                font_size: FontSize::Px(17.0),
                                ..default()
                            },
                            TextColor(TEXT),
                        ),
                    ],
                ),
                (
                    Node {
                        padding: UiRect::all(px(14)),
                        flex_direction: FlexDirection::Column,
                        row_gap: px(4),
                        ..default()
                    },
                    BackgroundColor(Color::srgba(0.02, 0.04, 0.05, 0.82)),
                    children![
                        (
                            Text::new("PULSE EMITTER"),
                            TextFont {
                                font_size: FontSize::Px(11.0),
                                ..default()
                            },
                            TextColor(ACCENT),
                        ),
                        (
                            Text::new("ENERGY 100%"),
                            WeaponReadout,
                            TextFont {
                                font_size: FontSize::Px(17.0),
                                ..default()
                            },
                            TextColor(TEXT),
                        ),
                    ],
                ),
                (secondary_button("ПАУЗА  /  ESC"), observe(pause_game)),
            ],
        ));

        parent.spawn((
            Node {
                width: percent(100),
                flex_direction: FlexDirection::Row,
                justify_content: JustifyContent::SpaceBetween,
                align_items: AlignItems::End,
                ..default()
            },
            children![
                (
                    Node {
                        width: px(142),
                        height: px(142),
                        border: UiRect::all(px(2)),
                        border_radius: BorderRadius::MAX,
                        align_items: AlignItems::Center,
                        justify_content: JustifyContent::Center,
                        ..default()
                    },
                    BackgroundColor(Color::srgba(0.05, 0.10, 0.12, 0.45)),
                    BorderColor::all(Color::srgba(0.35, 0.70, 0.69, 0.75)),
                    children![(
                        Text::new("MOVE"),
                        TextFont {
                            font_size: FontSize::Px(14.0),
                            ..default()
                        },
                        TextColor(TEXT),
                    )],
                ),
                (
                    Node {
                        flex_direction: FlexDirection::Column,
                        align_items: AlignItems::End,
                        row_gap: px(10),
                        ..default()
                    },
                    children![
                        (
                            Text::new("ПРАВАЯ СТОРОНА — ОБЗОР"),
                            TextFont {
                                font_size: FontSize::Px(11.0),
                                ..default()
                            },
                            TextColor(MUTED),
                        ),
                        (action_button("PULSE  /  FIRE"), observe(request_pulse)),
                        (secondary_button("RECHARGE"), observe(request_recharge)),
                    ],
                ),
            ],
        ));
    });

    // Context feedback sits below the reticle.
    commands.spawn((
        UiLayer::Hud,
        Node {
            position_type: PositionType::Absolute,
            left: percent(50),
            top: percent(55),
            ..default()
        },
        Text::new("НАВЕДИСЬ НА ДРОН И НАЖМИ PULSE"),
        CombatFeedbackReadout,
        TextFont {
            font_size: FontSize::Px(14.0),
            ..default()
        },
        TextColor(TEXT),
        Visibility::Hidden,
    ));

    // Center reticle for aiming at the floating training targets.
    commands.spawn((
        UiLayer::Hud,
        Node {
            position_type: PositionType::Absolute,
            left: percent(50),
            top: percent(50),
            ..default()
        },
        Text::new("+"),
        TextFont {
            font_size: FontSize::Px(30.0),
            ..default()
        },
        TextColor(ACCENT),
        Visibility::Hidden,
    ));
}

fn spawn_pause(commands: &mut Commands) {
    let root = commands
        .spawn((
            UiLayer::Pause,
            Node {
                width: percent(100),
                height: percent(100),
                align_items: AlignItems::Center,
                justify_content: JustifyContent::Center,
                ..default()
            },
            BackgroundColor(Color::srgba(0.012, 0.02, 0.028, 0.94)),
            Visibility::Hidden,
        ))
        .id();

    commands.entity(root).with_children(|parent| {
        parent.spawn((
            Node {
                width: px(460),
                max_width: percent(92),
                padding: UiRect::all(px(36)),
                flex_direction: FlexDirection::Column,
                align_items: AlignItems::Stretch,
                row_gap: px(14),
                border: UiRect::all(px(1)),
                ..default()
            },
            BackgroundColor(PANEL),
            BorderColor::all(Color::srgb(0.16, 0.28, 0.30)),
            children![
                (
                    Text::new("ПАУЗА"),
                    TextFont {
                        font_size: FontSize::Px(42.0),
                        ..default()
                    },
                    TextColor(TEXT),
                ),
                (
                    Text::new("Тренировка приостановлена."),
                    TextFont {
                        font_size: FontSize::Px(16.0),
                        ..default()
                    },
                    TextColor(MUTED),
                ),
                (action_button("ПРОДОЛЖИТЬ"), observe(resume_game)),
                (secondary_button("НАСТРОЙКИ"), observe(open_settings)),
                (secondary_button("В ГЛАВНОЕ МЕНЮ"), observe(back_to_menu)),
            ],
        ));
    });
}

fn spawn_results(commands: &mut Commands) {
    let root = commands
        .spawn((
            UiLayer::Results,
            Node {
                width: percent(100),
                height: percent(100),
                align_items: AlignItems::Center,
                justify_content: JustifyContent::Center,
                ..default()
            },
            BackgroundColor(Color::srgba(0.012, 0.02, 0.028, 0.97)),
            Visibility::Hidden,
        ))
        .id();

    commands.entity(root).with_children(|parent| {
        parent.spawn((
            Node {
                width: px(520),
                max_width: percent(92),
                padding: UiRect::all(px(36)),
                flex_direction: FlexDirection::Column,
                row_gap: px(18),
                border: UiRect::all(px(1)),
                ..default()
            },
            BackgroundColor(PANEL),
            BorderColor::all(Color::srgb(0.16, 0.28, 0.30)),
            children![
                (
                    Text::new("СЕССИЯ ЗАВЕРШЕНА"),
                    TextFont {
                        font_size: FontSize::Px(34.0),
                        ..default()
                    },
                    TextColor(TEXT),
                ),
                (
                    Text::new("ИТОГИ ТРЕНИРОВКИ"),
                    ResultsReadout,
                    TextFont {
                        font_size: FontSize::Px(16.0),
                        ..default()
                    },
                    TextColor(MUTED),
                ),
                (action_button("ПОВТОРИТЬ"), observe(start_game)),
                (secondary_button("В ГЛАВНОЕ МЕНЮ"), observe(back_to_menu)),
            ],
        ));
    });
}

fn action_button(label: &str) -> impl Bundle {
    (
        PrimaryActionButton,
        UiButton,
        Hovered::default(),
        Node {
            width: px(330),
            min_height: px(58),
            padding: UiRect::axes(px(20), px(12)),
            align_items: AlignItems::Center,
            justify_content: JustifyContent::Center,
            border: UiRect::all(px(1)),
            border_radius: BorderRadius::all(px(5)),
            margin: UiRect::bottom(px(3)),
            ..default()
        },
        BackgroundColor(Color::srgb(0.10, 0.42, 0.42)),
        BorderColor::all(ACCENT),
        children![(
            Text::new(label.to_owned()),
            TextFont {
                font_size: FontSize::Px(17.0),
                ..default()
            },
            TextColor(TEXT),
        )],
    )
}

fn secondary_button(label: &str) -> impl Bundle {
    (
        UiButton,
        Hovered::default(),
        Node {
            min_width: px(190),
            min_height: px(54),
            padding: UiRect::axes(px(18), px(10)),
            align_items: AlignItems::Center,
            justify_content: JustifyContent::Center,
            border: UiRect::all(px(1)),
            border_radius: BorderRadius::all(px(5)),
            ..default()
        },
        BackgroundColor(PANEL_LIGHT),
        BorderColor::all(Color::srgb(0.22, 0.34, 0.36)),
        children![(
            Text::new(label.to_owned()),
            TextFont {
                font_size: FontSize::Px(14.0),
                ..default()
            },
            TextColor(TEXT),
        )],
    )
}

fn sync_screen_visibility(screen: Res<GameScreen>, mut layers: Query<(&UiLayer, &mut Visibility)>) {
    for (layer, mut visibility) in &mut layers {
        let visible = matches!(
            (*layer, *screen),
            (UiLayer::MainMenu, GameScreen::MainMenu)
                | (UiLayer::Settings, GameScreen::Settings)
                | (UiLayer::Help, GameScreen::Help)
                | (UiLayer::Hud, GameScreen::Playing)
                | (UiLayer::Pause, GameScreen::Paused)
                | (UiLayer::Results, GameScreen::Results)
        );
        *visibility = if visible {
            Visibility::Visible
        } else {
            Visibility::Hidden
        };
    }
}

fn style_buttons(
    mut buttons: Query<
        (
            &Hovered,
            Has<Pressed>,
            Has<PrimaryActionButton>,
            &mut BackgroundColor,
        ),
        With<UiButton>,
    >,
) {
    for (hovered, pressed, primary, mut background) in &mut buttons {
        background.0 = if pressed {
            Color::srgb(0.15, 0.58, 0.56)
        } else if hovered.get() {
            Color::srgb(0.12, 0.34, 0.35)
        } else if primary {
            Color::srgb(0.10, 0.42, 0.42)
        } else {
            PANEL_LIGHT
        };
    }
}

fn update_sensitivity_label(
    settings: Res<GameSettings>,
    mut labels: Query<&mut Text, With<SettingsLabel>>,
) {
    if !settings.is_changed() {
        return;
    }
    for mut text in &mut labels {
        text.0 = format!("{:.4}", settings.look_sensitivity);
    }
}

fn handle_escape(
    keyboard: Res<ButtonInput<KeyCode>>,
    mut screen: ResMut<GameScreen>,
    mut cursors: Query<&mut CursorOptions, With<PrimaryWindow>>,
) {
    if !keyboard.just_pressed(KeyCode::Escape) {
        return;
    }

    match *screen {
        GameScreen::Playing => {
            *screen = GameScreen::Paused;
            set_cursor(&mut cursors, false);
        }
        GameScreen::Paused => {
            *screen = GameScreen::Playing;
            set_cursor(&mut cursors, true);
        }
        GameScreen::Settings | GameScreen::Help | GameScreen::Results => {
            *screen = GameScreen::MainMenu;
            set_cursor(&mut cursors, false);
        }
        GameScreen::MainMenu => {}
    }
}

fn set_cursor(cursors: &mut Query<&mut CursorOptions, With<PrimaryWindow>>, locked: bool) {
    for mut cursor in cursors.iter_mut() {
        cursor.visible = !locked;
        cursor.grab_mode = if locked {
            CursorGrabMode::Locked
        } else {
            CursorGrabMode::None
        };
    }
}

fn start_game(
    _: On<Activate>,
    mut screen: ResMut<GameScreen>,
    mut request: ResMut<SessionCommand>,
    mut cursors: Query<&mut CursorOptions, With<PrimaryWindow>>,
) {
    request.start_requested = true;
    *screen = GameScreen::Playing;
    set_cursor(&mut cursors, true);
}

fn open_settings(
    _: On<Activate>,
    mut screen: ResMut<GameScreen>,
    mut cursors: Query<&mut CursorOptions, With<PrimaryWindow>>,
) {
    *screen = GameScreen::Settings;
    set_cursor(&mut cursors, false);
}

fn open_help(
    _: On<Activate>,
    mut screen: ResMut<GameScreen>,
    mut cursors: Query<&mut CursorOptions, With<PrimaryWindow>>,
) {
    *screen = GameScreen::Help;
    set_cursor(&mut cursors, false);
}

fn back_to_menu(
    _: On<Activate>,
    mut screen: ResMut<GameScreen>,
    mut cursors: Query<&mut CursorOptions, With<PrimaryWindow>>,
) {
    *screen = GameScreen::MainMenu;
    set_cursor(&mut cursors, false);
}

fn pause_game(
    _: On<Activate>,
    mut screen: ResMut<GameScreen>,
    mut cursors: Query<&mut CursorOptions, With<PrimaryWindow>>,
) {
    if *screen == GameScreen::Playing {
        *screen = GameScreen::Paused;
        set_cursor(&mut cursors, false);
    }
}

fn resume_game(
    _: On<Activate>,
    mut screen: ResMut<GameScreen>,
    mut cursors: Query<&mut CursorOptions, With<PrimaryWindow>>,
) {
    *screen = GameScreen::Playing;
    set_cursor(&mut cursors, true);
}

fn request_pulse(_: On<Activate>, mut pulse: ResMut<PulseFireControl>) {
    pulse.requested = true;
}

fn request_recharge(_: On<Activate>, mut pulse: ResMut<PulseFireControl>) {
    pulse.recharge_requested = true;
}

fn increase_sensitivity(_: On<Activate>, mut settings: ResMut<GameSettings>) {
    settings.look_sensitivity = (settings.look_sensitivity * 1.25).clamp(0.0008, 0.008);
}

fn decrease_sensitivity(_: On<Activate>, mut settings: ResMut<GameSettings>) {
    settings.look_sensitivity = (settings.look_sensitivity / 1.25).clamp(0.0008, 0.008);
}
