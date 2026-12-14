"""CSMobile training arena.

The gameplay module is deliberately self-contained: it builds the arena,
creates the player and training drones, manages touch/keyboard input, updates
the camera, handles pulse/target interactions, and owns the in-game HUD.

The activity is an original, non-realistic arcade training mode. It uses no
external game assets and no real-world weapon simulation.
"""
from __future__ import annotations

import math
import random
from typing import Any

from direct.gui.DirectGui import DirectButton, DirectFrame
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import (
    AmbientLight,
    DirectionalLight,
    PointLight,
    TextNode,
    Vec3,
    Vec4,
)

from models.arena_assets import build_drone_model, build_player_model


class CSMobileGame:
    """A polished third-person training arena with desktop and touch controls."""

    ARENA_LIMIT = 11.35
    PLAYER_SPEED = 4.2
    TOUCH_STEP = 0.62
    TURN_STEP = 13.0
    PULSE_SPEED = 19.0
    PULSE_COOLDOWN = 0.24
    MAX_PULSES = 10

    COLORS = {
        "background": (0.018, 0.032, 0.045, 1),
        "floor": (0.105, 0.145, 0.165, 1),
        "floor_alt": (0.13, 0.18, 0.19, 1),
        "wall": (0.075, 0.12, 0.145, 1),
        "wall_panel": (0.105, 0.19, 0.21, 1),
        "metal": (0.16, 0.23, 0.25, 1),
        "dark": (0.035, 0.065, 0.078, 1),
        "teal": (0.18, 0.78, 0.76, 1),
        "gold": (0.96, 0.65, 0.25, 1),
        "white": (0.91, 0.95, 0.94, 1),
        "muted": (0.55, 0.67, 0.69, 1),
        "pulse": (0.28, 0.95, 1.0, 1),
    }

    def __init__(self, app: Any) -> None:
        self.app = app
        self.root = app.render.attachNewNode("csmobile-gameplay")
        self.elapsed = 0.0
        self.score = 0
        self.health = 100
        self.yaw = 0.0
        self.keys: set[str] = set()
        self.projectiles: list[dict[str, Any]] = []
        self.targets: list[dict[str, Any]] = []
        self.ui: list[Any] = []
        self.respawn_tasks: set[str] = set()
        self.last_fire_time = -10.0
        self.paused = False
        self.destroyed = False
        self.aspect = self._read_aspect()

        self._configure_camera()
        self._build_lighting()
        self._build_arena()
        self._build_player()
        self._build_targets()
        self._build_hud()
        self._bind_input()

        self.app.setBackgroundColor(*self.COLORS["background"])
        self.app.taskMgr.add(self._update, "csmobile-gameplay-update")

    # ------------------------------------------------------------------
    # Basic scene helpers
    # ------------------------------------------------------------------

    def _read_aspect(self) -> float:
        """Return the current aspect ratio with a safe fallback."""
        try:
            return max(0.9, float(self.app.getAspectRatio()))
        except (AttributeError, TypeError, ValueError):
            return 1.333

    def _solid_model(self, node: Any, color: tuple[float, float, float, float]):
        """Remove sample textures and apply a solid material tint."""
        node.setTextureOff(1)
        node.setColor(*color)
        node.setTwoSided(True)
        return node

    def _box(
        self,
        parent: Any,
        name: str,
        pos: tuple[float, float, float],
        scale: tuple[float, float, float],
        color: tuple[float, float, float, float],
        hpr: tuple[float, float, float] = (0, 0, 0),
    ):
        node = self.app.loader.loadModel("models/box")
        node.setName(name)
        node.reparentTo(parent)
        node.setPos(*pos)
        node.setScale(*scale)
        node.setHpr(*hpr)
        return self._solid_model(node, color)

    def _sphere(
        self,
        parent: Any,
        name: str,
        pos: tuple[float, float, float],
        scale: tuple[float, float, float],
        color: tuple[float, float, float, float],
    ):
        node = self.app.loader.loadModel("models/misc/sphere")
        node.setName(name)
        node.reparentTo(parent)
        node.setPos(*pos)
        node.setScale(*scale)
        return self._solid_model(node, color)

    def _configure_camera(self) -> None:
        """Use a third-person camera that stays inside the arena walls."""
        lens = self.app.camLens
        lens.setFov(72)
        lens.setNearFar(0.1, 120.0)

        self.player_start = Vec3(0, -6.4, 0)
        self.camera_distance = 4.6
        self.camera_height = 4.25
        self.camera_smoothing = 5.5

        # The previous camera sat behind the rear wall. Starting inside the
        # arena avoids the wall occluding the entire play space.
        self.app.camera.setPos(0, -10.7, self.camera_height)
        self.app.camera.lookAt(0, -3.4, 1.1)

    # ------------------------------------------------------------------
    # Lighting and environment
    # ------------------------------------------------------------------

    def _build_lighting(self) -> None:
        ambient = AmbientLight("arena-ambient")
        ambient.setColor(Vec4(0.66, 0.72, 0.75, 1))
        self.root.setLight(self.root.attachNewNode(ambient))

        key = DirectionalLight("arena-key")
        key.setColor(Vec4(0.95, 0.91, 0.82, 1))
        key_node = self.root.attachNewNode(key)
        key_node.setHpr(-32, -52, 0)
        self.root.setLight(key_node)

        fill = PointLight("arena-cool-fill")
        fill.setColor(Vec4(0.16, 0.42, 0.52, 1))
        fill.setAttenuation(Vec3(1, 0, 0.025))
        fill_node = self.root.attachNewNode(fill)
        fill_node.setPos(-7, -1, 5)
        self.root.setLight(fill_node)

        warm = PointLight("arena-warm-fill")
        warm.setColor(Vec4(0.46, 0.25, 0.10, 1))
        warm.setAttenuation(Vec3(1, 0, 0.03))
        warm_node = self.root.attachNewNode(warm)
        warm_node.setPos(7, 5, 4)
        self.root.setLight(warm_node)

    def _build_arena(self) -> None:
        """Create a readable arena with floor markings and simple cover."""
        c = self.COLORS

        # Main floor and the outer boundary.
        self._box(
            self.root, "arena-floor", (0, 0, -0.28),
            (13.0, 13.0, 0.28), c["floor"],
        )
        self._box(
            self.root, "arena-floor-inner", (0, 0, 0.005),
            (10.8, 10.8, 0.012), c["floor_alt"],
        )

        wall_height = 2.8
        self._box(
            self.root, "arena-wall-left", (-13.0, 0, wall_height),
            (0.18, 13.0, wall_height), c["wall"],
        )
        self._box(
            self.root, "arena-wall-right", (13.0, 0, wall_height),
            (0.18, 13.0, wall_height), c["wall"],
        )
        self._box(
            self.root, "arena-wall-front", (0, -13.0, wall_height),
            (13.0, 0.18, wall_height), c["wall"],
        )
        self._box(
            self.root, "arena-wall-back", (0, 13.0, wall_height),
            (13.0, 0.18, wall_height), c["wall"],
        )

        # A low illuminated trim makes the floor boundary easy to read.
        for x in (-12.68, 12.68):
            self._box(
                self.root, "wall-base-trim", (x, 0, 0.12),
                (0.035, 12.7, 0.045), c["teal"],
            )
        for y in (-12.68, 12.68):
            self._box(
                self.root, "wall-base-trim", (0, y, 0.12),
                (12.7, 0.035, 0.045), c["teal"],
            )

        # Floor grid: subtle lines, not bright enough to hide targets.
        for grid in range(-10, 11, 2):
            self._box(
                self.root, "floor-grid-x", (grid, 0, 0.027),
                (0.012, 10.7, 0.008), (0.20, 0.28, 0.29, 1),
            )
            self._box(
                self.root, "floor-grid-y", (0, grid, 0.027),
                (10.7, 0.012, 0.008), (0.20, 0.28, 0.29, 1),
            )

        # Large wall panels give the arena a clear sense of scale.
        for y in (-8.0, -3.0, 2.0, 7.0):
            self._box(
                self.root, "left-wall-panel", (-12.76, y, 2.0),
                (0.035, 1.25, 1.25), c["wall_panel"],
            )
            self._box(
                self.root, "right-wall-panel", (12.76, y, 2.0),
                (0.035, 1.25, 1.25), c["wall_panel"],
            )

        for x in (-8.0, -3.0, 3.0, 8.0):
            self._box(
                self.root, "rear-wall-panel", (x, 12.76, 2.0),
                (1.25, 0.035, 1.25), c["wall_panel"],
            )

        # Corner columns and their top caps.
        for x in (-11.6, 11.6):
            for y in (-11.6, 11.6):
                self._box(
                    self.root, "arena-column", (x, y, 1.65),
                    (0.42, 0.42, 1.65), c["metal"],
                )
                self._box(
                    self.root, "arena-column-cap", (x, y, 3.32),
                    (0.53, 0.53, 0.09), c["gold"],
                )

        # Training cover blocks. They are scenery, not destructible objects.
        cover_positions = [
            (-7.0, -1.7), (-3.4, 2.3), (3.4, 2.0),
            (7.0, -0.5), (-5.7, 7.0), (5.7, 7.0),
        ]
        for index, (x, y) in enumerate(cover_positions):
            height = 0.72 if index % 2 == 0 else 0.95
            self._box(
                self.root, "cover-block",
                (x, y, height),
                (0.72, 0.62, height),
                (0.19, 0.26, 0.28, 1),
            )
            self._box(
                self.root, "cover-block-top",
                (x, y, height * 2 + 0.025),
                (0.75, 0.65, 0.035),
                c["metal"],
            )
            self._box(
                self.root, "cover-block-accent",
                (x, y - 0.635, height),
                (0.35, 0.025, 0.055),
                c["gold"],
            )

        # A central training pad adds a visual landmark.
        self._sphere(
            self.root, "central-training-pad", (0, 1.0, 0.045),
            (1.8, 1.8, 0.035), (0.08, 0.22, 0.24, 1),
        )
        self._sphere(
            self.root, "central-training-pad-inner", (0, 1.0, 0.075),
            (1.15, 1.15, 0.025), (0.13, 0.31, 0.32, 1),
        )

        # Decorative floor lights and wall indicators.
        for x in (-9.8, -6.6, 6.6, 9.8):
            self._box(
                self.root, "floor-light-strip", (x, -10.9, 0.045),
                (0.055, 0.9, 0.018), c["gold"],
            )
        for x in (-8.5, 0, 8.5):
            self._box(
                self.root, "rear-wall-light", (x, 12.70, 2.8),
                (0.55, 0.04, 0.055), c["teal"],
            )

    # ------------------------------------------------------------------
    # Player and training targets
    # ------------------------------------------------------------------

    def _build_player(self) -> None:
        self.player = build_player_model(self.app.loader, self.root)
        self.player.setName("csmobile-player")
        self.player.setPos(self.player_start)
        self.player.setH(self.yaw)

        # A soft marker under the character makes its position clear.
        self.player_marker = self._sphere(
            self.root, "player-position-marker",
            (self.player_start.x, self.player_start.y, 0.055),
            (0.62, 0.62, 0.025), (0.10, 0.39, 0.41, 1),
        )

    def _build_targets(self) -> None:
        positions = [
            (-8.4, 4.2), (-4.2, 8.7), (0.0, 9.1),
            (4.4, 8.2), (8.3, 4.2), (0.0, 4.1),
        ]
        for index, (x, y) in enumerate(positions):
            node = build_drone_model(self.app.loader, self.root, index)
            node.setPos(x, y, 2.0 + (index % 2) * 0.35)
            target = {
                "id": index,
                "node": node,
                "base": (x, y),
                "phase": index * 0.91,
                "active": True,
                "radius": 0.82,
            }
            self.targets.append(target)

            self._sphere(
                self.root, "target-floor-marker",
                (x, y, 0.06), (0.60, 0.60, 0.022),
                (0.07, 0.29, 0.31, 1),
            )

    # ------------------------------------------------------------------
    # HUD and controls
    # ------------------------------------------------------------------

    def _add_text(
        self,
        text: str,
        pos: tuple[float, float],
        scale: float,
        color: tuple[float, float, float, float] | None = None,
        align: int = TextNode.ALeft,
    ):
        item = OnscreenText(
            text=text,
            pos=pos,
            scale=scale,
            fg=color or self.COLORS["white"],
            align=align,
            mayChange=True,
            parent=self.app.aspect2d,
        )
        self.ui.append(item)
        return item

    def _add_panel(
        self,
        pos: tuple[float, float, float],
        frame_size: tuple[float, float, float, float],
        color: tuple[float, float, float, float],
    ):
        panel = DirectFrame(
            parent=self.app.aspect2d,
            frameColor=color,
            frameSize=frame_size,
            pos=pos,
            relief=1,
        )
        self.ui.append(panel)
        return panel

    def _add_button(
        self,
        label: str,
        pos: tuple[float, float, float],
        width: float,
        height: float,
        command,
        accent: bool = False,
    ):
        """Create a button with an explicit size and no inherited scaling."""
        if accent:
            frame_color = (0.73, 0.48, 0.20, 0.98)
            text_color = (0.035, 0.065, 0.075, 1)
        else:
            frame_color = (0.075, 0.13, 0.16, 0.96)
            text_color = self.COLORS["white"]

        button = DirectButton(
            parent=self.app.aspect2d,
            text=label,
            text_scale=0.034,
            text_fg=text_color,
            text_align=TextNode.ACenter,
            text_pos=(0, -0.012),
            frameSize=(-width / 2, width / 2, -height / 2, height / 2),
            frameColor=frame_color,
            borderWidth=(0.004, 0.004),
            relief=1,
            pos=pos,
            scale=1,
            command=command,
            pressEffect=True,
        )
        self.ui.append(button)
        return button

    def _build_hud(self) -> None:
        """Build a compact HUD with responsive left/right control clusters."""
        self.aspect = self._read_aspect()
        left_edge = -self.aspect + 0.10
        right_edge = self.aspect - 0.10

        self.score_text = self._add_text(
            "SCORE  0000", (left_edge, 0.91), 0.044,
            self.COLORS["white"],
        )
        self.health_text = self._add_text(
            "HEALTH  100", (left_edge, 0.83), 0.029,
            self.COLORS["teal"],
        )
        self.stage_text = self._add_text(
            "CSMOBILE  /  TRAINING ARENA",
            (0, 0.92), 0.028, self.COLORS["muted"],
            TextNode.ACenter,
        )
        self.target_text = self._add_text(
            "TARGETS  06", (0, 0.86), 0.023,
            self.COLORS["muted"], TextNode.ACenter,
        )

        # The top-right menu button has a fixed, deliberately small frame.
        self._add_button(
            "MENU", (right_edge - 0.13, 0, 0.89),
            0.30, 0.085, self.app._return_to_menu,
        )

        # Left side: four clearly labelled movement buttons.
        left_x = -self.aspect + 0.34
        self._add_text(
            "MOVE", (left_x, -0.48), 0.022,
            self.COLORS["muted"], TextNode.ACenter,
        )
        self._add_button(
            "UP", (left_x, 0, -0.61),
            0.17, 0.105, lambda: self._touch_move(1, 0),
        )
        self._add_button(
            "LEFT", (left_x - 0.19, 0, -0.76),
            0.17, 0.105, lambda: self._touch_move(0, -1),
        )
        self._add_button(
            "RIGHT", (left_x + 0.19, 0, -0.76),
            0.17, 0.105, lambda: self._touch_move(0, 1),
        )
        self._add_button(
            "DOWN", (left_x, 0, -0.91),
            0.17, 0.105, lambda: self._touch_move(-1, 0),
        )

        # Right side: rotate and pulse controls.
        right_x = self.aspect - 0.34
        self._add_text(
            "AIM", (right_x, -0.48), 0.022,
            self.COLORS["muted"], TextNode.ACenter,
        )
        self._add_button(
            "TURN -", (right_x - 0.16, 0, -0.61),
            0.21, 0.105, lambda: self._turn(-self.TURN_STEP),
        )
        self._add_button(
            "TURN +", (right_x + 0.16, 0, -0.61),
            0.21, 0.105, lambda: self._turn(self.TURN_STEP),
        )
        self._add_button(
            "PULSE", (right_x, 0, -0.82),
            0.38, 0.13, self._fire, accent=True,
        )

        self.status_text = self._add_text(
            "WASD: MOVE    Q/E: TURN    SPACE: PULSE",
            (0, -0.965), 0.018, self.COLORS["muted"],
            TextNode.ACenter,
        )

        # Thin HUD separators are intentionally small and cannot cover the
        # 3D view even on a 4:3 window.
        self._add_panel(
            (0, 0, 0.785),
            (-self.aspect + 0.08, self.aspect - 0.08, -0.004, 0.004),
            (0.16, 0.28, 0.30, 0.58),
        )

    # ------------------------------------------------------------------
    # Input handling
    # ------------------------------------------------------------------

    def _bind_input(self) -> None:
        key_map = {
            "w": "forward",
            "s": "backward",
            "a": "left",
            "d": "right",
        }
        self.key_map = key_map

        for key in key_map:
            self.app.accept(key, self._set_key, [key, True])
            self.app.accept(key + "-up", self._set_key, [key, False])

        self.app.accept("q", self._turn, [-self.TURN_STEP])
        self.app.accept("e", self._turn, [self.TURN_STEP])
        self.app.accept("space", self._fire)
        self.app.accept("escape", self._toggle_pause)

    def _set_key(self, key: str, pressed: bool) -> None:
        if pressed:
            self.keys.add(key)
        else:
            self.keys.discard(key)

    def _touch_move(self, forward: float, strafe: float) -> None:
        """Move a fixed, comfortable step when a mobile control is tapped."""
        if self.paused or self.destroyed:
            return
        self._translate_player(
            forward * self.TOUCH_STEP,
            strafe * self.TOUCH_STEP,
        )

    def _translate_player(self, forward_amount: float, strafe_amount: float) -> None:
        angle = math.radians(self.yaw)
        forward_x = math.sin(angle)
        forward_y = math.cos(angle)
        right_x = math.cos(angle)
        right_y = -math.sin(angle)

        dx = forward_x * forward_amount + right_x * strafe_amount
        dy = forward_y * forward_amount + right_y * strafe_amount

        x, y, z = self.player.getPos()
        new_x = max(-self.ARENA_LIMIT, min(self.ARENA_LIMIT, x + dx))
        new_y = max(-self.ARENA_LIMIT, min(self.ARENA_LIMIT, y + dy))
        self.player.setPos(new_x, new_y, z)
        self.player_marker.setPos(new_x, new_y, 0.055)

    def _turn(self, amount: float) -> None:
        if self.paused or self.destroyed:
            return
        self.yaw = (self.yaw + amount) % 360.0
        self.player.setH(self.yaw)

    # ------------------------------------------------------------------
    # Pulse and target interaction
    # ------------------------------------------------------------------

    def _fire(self) -> None:
        if self.paused or self.destroyed:
            return
        if self.elapsed - self.last_fire_time < self.PULSE_COOLDOWN:
            return
        self.last_fire_time = self.elapsed

        direction = self.player.getQuat(self.root).getForward()
        start = (
            self.player.getPos(self.root)
            + direction * 0.78
            + Vec3(0, 0, 1.35)
        )
        pulse = self._sphere(
            self.root, "energy-pulse", tuple(start),
            (0.105, 0.105, 0.105), self.COLORS["pulse"],
        )

        self.projectiles.append({
            "node": pulse,
            "direction": Vec3(direction),
            "life": 1.35,
        })

        while len(self.projectiles) > self.MAX_PULSES:
            oldest = self.projectiles.pop(0)
            oldest["node"].removeNode()

        self.status_text.setText("PULSE SENT  /  TAG THE FLOATING TARGETS")

    def _update_projectiles(self, dt: float) -> None:
        for pulse in tuple(self.projectiles):
            node = pulse["node"]
            position = node.getPos(self.root)
            position += pulse["direction"] * (self.PULSE_SPEED * dt)
            node.setPos(position)
            pulse["life"] -= dt

            hit_target = None
            for target in self.targets:
                if not target["active"]:
                    continue
                target_position = target["node"].getPos(self.root)
                if (target_position - position).length() <= target["radius"]:
                    hit_target = target
                    break

            if hit_target is not None:
                self._on_target_tagged(hit_target)
                pulse["life"] = 0

            if pulse["life"] <= 0 or abs(position.x) > 15 or abs(position.y) > 15:
                node.removeNode()
                if pulse in self.projectiles:
                    self.projectiles.remove(pulse)

    def _on_target_tagged(self, target: dict[str, Any]) -> None:
        target["active"] = False
        target["node"].hide()
        self.score += 100
        self._update_hud_values()
        self.status_text.setText("TARGET TAGGED  /  +100 POINTS")
        self._schedule_target_respawn(target)

    def _schedule_target_respawn(self, target: dict[str, Any]) -> None:
        task_name = "csmobile-respawn-target-%d" % target["id"]
        if task_name in self.respawn_tasks:
            self.app.taskMgr.remove(task_name)
            self.respawn_tasks.discard(task_name)

        self.respawn_tasks.add(task_name)

        def respawn(task):
            self.respawn_tasks.discard(task_name)
            if self.destroyed:
                return task.done

            x = random.uniform(-8.8, 8.8)
            y = random.uniform(1.8, 9.8)
            target["base"] = (x, y)
            target["node"].setPos(x, y, 2.0)
            target["node"].setH(0)
            target["node"].show()
            target["active"] = True
            self._update_hud_values()
            return task.done

        self.app.taskMgr.doMethodLater(1.15, respawn, task_name)

    # ------------------------------------------------------------------
    # Camera, animation and main update loop
    # ------------------------------------------------------------------

    def _update_player_from_keyboard(self, dt: float) -> None:
        if self.paused:
            return

        forward_axis = float("w" in self.keys) - float("s" in self.keys)
        strafe_axis = float("d" in self.keys) - float("a" in self.keys)
        magnitude = math.hypot(forward_axis, strafe_axis)

        if magnitude <= 0:
            return

        forward_axis /= magnitude
        strafe_axis /= magnitude
        distance = self.PLAYER_SPEED * dt

        self._translate_player(
            forward_axis * distance,
            strafe_axis * distance,
        )

    def _update_camera(self, dt: float) -> None:
        x, y, _ = self.player.getPos()
        angle = math.radians(self.yaw)
        forward_x = math.sin(angle)
        forward_y = math.cos(angle)

        desired = Vec3(
            x - forward_x * self.camera_distance,
            y - forward_y * self.camera_distance,
            self.camera_height,
        )
        current = self.app.camera.getPos()
        blend = 1.0 - math.exp(-self.camera_smoothing * dt)
        self.app.camera.setPos(current + (desired - current) * blend)

        look_at = Vec3(
            x + forward_x * 2.0,
            y + forward_y * 2.0,
            1.12,
        )
        self.app.camera.lookAt(look_at)

    def _update_targets(self) -> None:
        for target in self.targets:
            if not target["active"]:
                continue
            x, y = target["base"]
            phase = target["phase"]
            bob = math.sin(self.elapsed * 1.8 + phase) * 0.24
            sway = math.sin(self.elapsed * 0.65 + phase) * 0.20
            target["node"].setPos(x + sway, y, 2.0 + bob)
            target["node"].setH(self.elapsed * 32.0 + phase * 25.0)

    def _update_hud_values(self) -> None:
        active_count = sum(1 for target in self.targets if target["active"])
        self.score_text.setText("SCORE  %04d" % self.score)
        self.health_text.setText("HEALTH  %03d" % self.health)
        self.target_text.setText("TARGETS  %02d" % active_count)

    def _update(self, task):
        if self.destroyed:
            return task.done

        dt = min(max(float(self.app.delta_time), 0.0), 0.05)
        if self.paused:
            return task.cont

        self.elapsed += dt
        self._update_player_from_keyboard(dt)
        self._update_targets()
        self._update_projectiles(dt)
        self._update_camera(dt)
        return task.cont

    # ------------------------------------------------------------------
    # Pause overlay
    # ------------------------------------------------------------------

    def _toggle_pause(self) -> None:
        if self.destroyed:
            return
        if self.paused:
            self._close_pause_panel()
        else:
            self._open_pause_panel()

    def _open_pause_panel(self) -> None:
        if self.pause_panel if hasattr(self, "pause_panel") else False:
            return
        self.paused = True
        self.keys.clear()

        self.pause_panel = DirectFrame(
            parent=self.app.aspect2d,
            frameColor=(0.015, 0.035, 0.045, 0.94),
            frameSize=(-0.47, 0.47, -0.35, 0.35),
            pos=(0, 0, 0),
            relief=1,
        )
        self.pause_title = OnscreenText(
            text="GAME PAUSED",
            pos=(0, 0.19),
            scale=0.060,
            fg=self.COLORS["white"],
            align=TextNode.ACenter,
            parent=self.app.aspect2d,
        )
        self.pause_hint = OnscreenText(
            text="Take a break or return to the main menu.",
            pos=(0, 0.08),
            scale=0.026,
            fg=self.COLORS["muted"],
            align=TextNode.ACenter,
            parent=self.app.aspect2d,
        )
        self.pause_resume = DirectButton(
            parent=self.app.aspect2d,
            text="RESUME",
            text_scale=0.040,
            text_fg=(0.03, 0.06, 0.07, 1),
            text_pos=(0, -0.012),
            frameSize=(-0.22, 0.22, -0.06, 0.06),
            frameColor=(0.73, 0.48, 0.20, 1),
            pos=(0, 0, -0.06),
            scale=1,
            command=self._close_pause_panel,
            pressEffect=True,
        )
        self.pause_menu = DirectButton(
            parent=self.app.aspect2d,
            text="MAIN MENU",
            text_scale=0.034,
            text_fg=self.COLORS["white"],
            text_pos=(0, -0.012),
            frameSize=(-0.22, 0.22, -0.06, 0.06),
            frameColor=(0.075, 0.13, 0.16, 1),
            pos=(0, 0, -0.22),
            scale=1,
            command=self.app._return_to_menu,
            pressEffect=True,
        )

    def _close_pause_panel(self) -> None:
        self.paused = False
        for name in ("pause_panel", "pause_title", "pause_hint",
                     "pause_resume", "pause_menu"):
            item = getattr(self, name, None)
            if item is not None:
                item.destroy()
                setattr(self, name, None)

    # ------------------------------------------------------------------
    # Resource cleanup
    # ------------------------------------------------------------------

    def destroy(self) -> None:
        """Remove tasks, input bindings, UI and scene nodes."""
        if self.destroyed:
            return
        self.destroyed = True
        self.paused = True

        self.app.taskMgr.remove("csmobile-gameplay-update")
        for task_name in tuple(self.respawn_tasks):
            self.app.taskMgr.remove(task_name)
        self.respawn_tasks.clear()

        for key in ("w", "a", "s", "d", "q", "e", "space", "escape"):
            self.app.ignore(key)
        for key in ("w", "a", "s", "d"):
            self.app.ignore(key + "-up")

        self._close_pause_panel()
        for item in self.ui:
            item.destroy()
        self.ui.clear()

        for pulse in self.projectiles:
            pulse["node"].removeNode()
        self.projectiles.clear()
        self.root.removeNode()
