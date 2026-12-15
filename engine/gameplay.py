"""CSMobile first-person scanning challenge.

An original arcade exploration game: find floating training drones in the
arena, align the reticle and scan them before the round timer expires.
"""
from __future__ import annotations

import math
import random
from typing import Any

from direct.gui import DirectGuiGlobals as DGG
from direct.gui.DirectGui import DirectButton, DirectFrame
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import (
    AmbientLight,
    DirectionalLight,
    Fog,
    PointLight,
    TextNode,
    Vec3,
    Vec4,
)

from engine.dtge import CollisionWorld, EntityRegistry, FirstPersonCamera
from engine.session import TrainingSession
from models.arena_assets import build_drone_model


class CSMobileGame:
    """First-person timed scanning challenge with desktop and touch controls."""

    ARENA_SIZE = 12.0
    LOOK_STEP = 6.0
    SCAN_COOLDOWN = 0.28
    SCAN_MAX_DISTANCE = 30.0
    SCAN_ANGLE_DEGREES = 8.0

    COLORS = {
        "background": (0.018, 0.030, 0.043, 1),
        "floor": (0.105, 0.145, 0.165, 1),
        "floor_inner": (0.13, 0.18, 0.19, 1),
        "wall": (0.065, 0.105, 0.13, 1),
        "panel": (0.105, 0.19, 0.21, 1),
        "metal": (0.16, 0.23, 0.25, 1),
        "teal": (0.18, 0.78, 0.76, 1),
        "gold": (0.96, 0.65, 0.25, 1),
        "white": (0.92, 0.96, 0.95, 1),
        "muted": (0.55, 0.67, 0.69, 1),
        "scan": (0.28, 0.95, 1.0, 1),
    }

    def __init__(self, app: Any) -> None:
        self.app = app
        self.root = app.scenes.create("gameplay")
        self.static_root = self.root.attachNewNode("static-arena-geometry")
        self.elapsed = 0.0
        self.session = TrainingSession()
        self.session.start()
        self.targets: list[dict[str, Any]] = []
        self.ui: list[Any] = []
        self.result_ui: list[Any] = []
        self.respawn_tasks: set[str] = set()
        self.paused = False
        self.destroyed = False
        self.session_recorded = False
        self.last_scan_time = -10.0
        self.scan_feedback_until = 0.0
        self.aimed_target = None
        self._last_displayed_time = -1
        self._active_keys: list[tuple[str, str]] = []
        self._action_keys: list[str] = []
        self._look_dragging = False
        self._last_look_pointer = None
        self.look_sensitivity = 150.0
        self.optional_lights: list[tuple[Any, int]] = []
        self.fog: Fog | None = None

        self.entities = EntityRegistry()
        self.world = CollisionWorld(half_extent=self.ARENA_SIZE, player_radius=0.34)

        self._build_world()
        self._build_obstacles()
        # Static architecture is combined to reduce render submissions.
        self.static_root.flattenStrong()
        self._build_lighting()
        self._setup_first_person_camera()
        self._build_viewmodel()
        self._spawn_targets()
        self._build_hud()
        self._bind_input()

        self.app.optimizer.add_quality_listener(self._apply_quality_level)
        self._apply_quality_level(self.app.optimizer.quality_level)
        self.app.setBackgroundColor(*self.COLORS["background"])
        self.app.taskMgr.add(self._update, "csmobile-fps-update")

    # ------------------------------------------------------------------
    # Scene primitives and level
    # ------------------------------------------------------------------

    def _solid(self, node, color):
        node.setTextureOff(1)
        node.setColor(*color)
        node.setTwoSided(True)
        return node

    def _box(self, name, pos, scale, color, hpr=(0, 0, 0)):
        node = self.app.loader.loadModel("models/box")
        node.setName(name)
        node.reparentTo(self.static_root)
        node.setPos(*pos)
        node.setScale(*scale)
        node.setHpr(*hpr)
        return self._solid(node, color)

    def _sphere(self, parent, name, pos, scale, color):
        node = self.app.loader.loadModel("models/misc/sphere")
        node.setName(name)
        node.reparentTo(parent)
        node.setPos(*pos)
        node.setScale(*scale)
        return self._solid(node, color)

    def _build_world(self) -> None:
        c = self.COLORS
        self._box("arena-floor", (0, 0, -0.30), (13, 13, 0.30), c["floor"])
        self._box("arena-floor-inset", (0, 0, 0.012), (10.8, 10.8, 0.018), c["floor_inner"])

        wall_z = 2.9
        self._box("north-wall", (0, 12.55, wall_z), (12.55, 0.22, wall_z), c["wall"])
        self._box("south-wall", (0, -12.55, wall_z), (12.55, 0.22, wall_z), c["wall"])
        self._box("east-wall", (12.55, 0, wall_z), (0.22, 12.55, wall_z), c["wall"])
        self._box("west-wall", (-12.55, 0, wall_z), (0.22, 12.55, wall_z), c["wall"])

        for x in (-12.25, 12.25):
            self._box("wall-trim", (x, 0, 0.10), (0.045, 12.1, 0.055), c["teal"])
        for y in (-12.25, 12.25):
            self._box("wall-trim", (0, y, 0.10), (12.1, 0.045, 0.055), c["teal"])

        for coordinate in range(-10, 11, 2):
            self._box("grid-line-x", (coordinate, 0, 0.038), (0.012, 10.3, 0.009), (0.20, 0.28, 0.29, 1))
            self._box("grid-line-y", (0, coordinate, 0.038), (10.3, 0.012, 0.009), (0.20, 0.28, 0.29, 1))

        for y in (-8.0, -4.0, 0.0, 4.0, 8.0):
            self._box("west-inset", (-12.30, y, 2.0), (0.055, 1.15, 1.15), c["panel"])
            self._box("east-inset", (12.30, y, 2.0), (0.055, 1.15, 1.15), c["panel"])
        for x in (-8.0, -4.0, 0.0, 4.0, 8.0):
            self._box("north-inset", (x, 12.30, 2.0), (1.15, 0.055, 1.15), c["panel"])

        for x in (-8.0, 0.0, 8.0):
            self._box("ceiling-rib", (x, 0, 5.55), (0.075, 11.8, 0.075), c["metal"])
        for y in (-8.0, 0.0, 8.0):
            self._box("ceiling-rib", (0, y, 5.55), (11.8, 0.075, 0.075), c["metal"])

        self._box("training-pad", (0, 1.4, 0.055), (2.1, 2.1, 0.045), (0.07, 0.22, 0.24, 1))
        self._box("training-pad-inner", (0, 1.4, 0.105), (1.45, 1.45, 0.025), (0.12, 0.32, 0.34, 1))
        self._box("training-pad-mark", (0, 1.4, 0.14), (0.045, 1.15, 0.012), c["gold"])
        self._box("training-pad-mark", (0, 1.4, 0.14), (1.15, 0.045, 0.012), c["gold"])

        for x in (-11.55, 11.55):
            for y in (-11.55, 11.55):
                self._box("corner-pylon-base", (x, y, 0.35), (0.50, 0.50, 0.35), c["metal"])
                self._box("corner-pylon", (x, y, 1.8), (0.29, 0.29, 1.1), c["panel"])
                self._box("corner-pylon-cap", (x, y, 2.95), (0.42, 0.42, 0.09), c["gold"])

        self.cover_layout = [
            (-7.2, -1.6, 0.85, 0.72, 0.65),
            (-3.8, 3.2, 0.95, 0.72, 0.65),
            (3.8, 3.2, 0.95, 0.72, 0.65),
            (7.2, -1.6, 0.85, 0.72, 0.65),
            (-6.2, 7.5, 0.80, 0.70, 0.62),
            (6.2, 7.5, 0.80, 0.70, 0.62),
        ]
        for x, y, height, half_width, half_depth in self.cover_layout:
            self._box("cover-block", (x, y, height), (half_width, half_depth, height), (0.18, 0.25, 0.28, 1))
            self._box("cover-block-cap", (x, y, height * 2 + 0.025), (half_width + 0.06, half_depth + 0.06, 0.035), c["metal"])
            self._box("cover-block-accent", (x, y - half_depth - 0.035, height), (0.30, 0.025, 0.045), c["gold"])
            self.world.add_box(x, y, half_width, half_depth, padding=0.34)

        self._box("beacon-base", (0, 10.0, 0.30), (0.8, 0.8, 0.30), c["metal"])
        self._box("beacon-light", (0, 10.0, 1.15), (0.12, 0.12, 0.70), c["teal"])
        self._sphere(self.root, "beacon-orb", (0, 10.0, 2.05), (0.30, 0.30, 0.30), c["gold"])

        # Scan stations identify the three round checkpoints.
        for x in (-4.2, 4.2):
            self._box("scan-station-base", (x, 9.6, 0.22), (0.65, 0.42, 0.22), c["metal"])
            self._box("scan-station-panel", (x, 9.6, 1.0), (0.06, 0.06, 0.65), c["teal"])

    def _build_lighting(self) -> None:
        ambient = AmbientLight("fps-ambient")
        ambient.setColor(Vec4(0.58, 0.66, 0.70, 1))
        self.root.setLight(self.root.attachNewNode(ambient))

        key = DirectionalLight("fps-key")
        key.setColor(Vec4(0.92, 0.91, 0.84, 1))
        key_node = self.root.attachNewNode(key)
        key_node.setHpr(-35, -48, 0)
        self.root.setLight(key_node)

        self.optional_lights = []
        for name, pos, color, min_quality in (
            ("cool-fill", (-7, -1, 4.5), (0.12, 0.38, 0.50, 1), 1),
            ("warm-fill", (7, 5, 4.0), (0.48, 0.25, 0.10, 1), 2),
            ("north-fill", (0, 10, 4.5), (0.10, 0.34, 0.38, 1), 1),
        ):
            light = PointLight(name)
            light.setColor(Vec4(*color))
            light.setAttenuation(Vec3(1, 0, 0.035))
            light_node = self.root.attachNewNode(light)
            light_node.setPos(*pos)
            self.optional_lights.append((light_node, min_quality))

        self.fog = Fog("training-arena-fog")
        self.fog.setColor(0.018, 0.030, 0.043)
        self.root.setFog(self.fog)

    def _build_obstacles(self) -> None:
        for x, y, half_x, half_y in (
            (-9.1, 3.0, 0.45, 0.45),
            (9.1, 3.0, 0.45, 0.45),
            (-9.1, 8.2, 0.45, 0.45),
            (9.1, 8.2, 0.45, 0.45),
        ):
            self._box("edge-console", (x, y, 0.72), (half_x, half_y, 0.72), (0.13, 0.22, 0.25, 1))
            self.world.add_box(x, y, half_x, half_y, padding=0.30)

    def _apply_quality_level(self, level: int) -> None:
        """Scale scene fog and optional fill lights with the DTGE quality tier."""
        level = max(0, min(2, int(level)))
        for light_node, required_level in self.optional_lights:
            if level >= required_level:
                self.root.setLight(light_node)
            else:
                self.root.clearLight(light_node)
        if self.fog is not None:
            self.fog.setExpDensity((0.032, 0.020, 0.012)[level])
        distances = (95.0, 135.0, 180.0)
        if self.app.camLens is not None:
            self.app.camLens.setFar(distances[level])

    # ------------------------------------------------------------------
    # Player camera and input
    # ------------------------------------------------------------------

    def _setup_first_person_camera(self) -> None:
        self.app.graphics.apply_camera(self.app.camLens)
        self.camera_controller = FirstPersonCamera(
            self.app.camera,
            start=(0.0, -9.0, 1.70),
            move_speed=5.1,
            min_pitch=-68.0,
            max_pitch=68.0,
        )
        self.camera_controller.update_presentation(1.0 / 60.0)

    def _view_primitive(self, name, pos, scale, color, spherical=False):
        model_path = "models/misc/sphere" if spherical else "models/box"
        node = self.app.loader.loadModel(model_path)
        node.setName(name)
        node.reparentTo(self.viewmodel)
        node.setPos(*pos)
        node.setScale(*scale)
        node.setTextureOff(1)
        node.setLightOff(1)
        node.setColor(*color)
        return node

    def _build_viewmodel(self) -> None:
        """Add a small non-weapon suit/glove silhouette for first-person depth."""
        self.viewmodel = self.app.camera.attachNewNode("dtge-fps-viewmodel")
        sleeve = (0.12, 0.22, 0.25, 1)
        sleeve_light = (0.20, 0.34, 0.36, 1)
        glove = (0.045, 0.075, 0.085, 1)
        accent = (0.10, 0.78, 0.76, 1)

        self._view_primitive("left-sleeve", (-0.48, 0.82, -0.74), (0.17, 0.43, 0.16), sleeve)
        self._view_primitive("right-sleeve", (0.48, 0.82, -0.74), (0.17, 0.43, 0.16), sleeve)
        self._view_primitive("left-glove", (-0.48, 1.08, -0.66), (0.16, 0.18, 0.13), glove, True)
        self._view_primitive("right-glove", (0.48, 1.08, -0.66), (0.16, 0.18, 0.13), glove, True)
        self._view_primitive("left-cuff", (-0.48, 0.98, -0.58), (0.18, 0.10, 0.045), sleeve_light)
        self._view_primitive("right-cuff", (0.48, 0.98, -0.58), (0.18, 0.10, 0.045), sleeve_light)
        self._view_primitive("wrist-display", (0.34, 0.91, -0.49), (0.12, 0.10, 0.035), glove)
        self._view_primitive("wrist-display-light", (0.34, 0.80, -0.48), (0.075, 0.018, 0.012), accent)

    def _bind_input(self) -> None:
        controls = (
            ("w", "forward"),
            ("s", "backward"),
            ("a", "left"),
            ("d", "right"),
            ("arrow_left", "look_left"),
            ("arrow_right", "look_right"),
            ("arrow_up", "look_up"),
            ("arrow_down", "look_down"),
        )
        for key, action in controls:
            self.app.input.bind_hold(key, action)
            self._active_keys.append((key, action))
        self.app.input.bind_action("space", self._scan)
        self.app.input.bind_action("escape", self._toggle_pause)
        self._action_keys.extend(("space", "escape"))

    # ------------------------------------------------------------------
    # Targets and entities
    # ------------------------------------------------------------------

    def _spawn_targets(self) -> None:
        positions = [
            (-8.3, 5.2), (-4.2, 8.4), (0.0, 8.9),
            (4.2, 8.4), (8.3, 5.2), (0.0, 3.9),
        ]
        for index, (x, y) in enumerate(positions):
            node = build_drone_model(self.app.loader, self.root, index, assets=self.app.assets)
            node.setPos(x, y, 2.3 + (index % 2) * 0.35)
            target = {
                "id": index,
                "node": node,
                "base": (x, y),
                "phase": index * 0.83,
                "active": True,
                "radius": 0.74,
                "highlighted": False,
            }
            self.targets.append(target)
            self._sphere(
                self.root, "target-floor-ring", (x, y, 0.065),
                (0.48, 0.48, 0.025), (0.06, 0.25, 0.27, 1),
            )

            def update_target(dt, item=target):
                if not item["active"]:
                    return
                bx, by = item["base"]
                phase = item["phase"]
                height = 2.3 + math.sin(self.elapsed * 1.8 + phase) * 0.23
                drift = math.sin(self.elapsed * 0.7 + phase) * 0.18
                item["node"].setPos(bx + drift, by, height)
                item["node"].setH(self.elapsed * 36.0 + phase * 25.0)

            self.entities.add("target-%02d" % index, node, update_target)

    # ------------------------------------------------------------------
    # HUD and touch layout
    # ------------------------------------------------------------------

    def _text(self, text, pos, scale, color=None, align=TextNode.ALeft):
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

    def _panel(self, pos, frame_size, color):
        item = DirectFrame(
            parent=self.app.aspect2d,
            frameColor=color,
            frameSize=frame_size,
            pos=pos,
            relief=1,
        )
        self.ui.append(item)
        return item

    def _button(self, label, pos, width, height, command, accent=False):
        frame = (0.70, 0.46, 0.18, 0.97) if accent else (0.055, 0.11, 0.14, 0.94)
        foreground = (0.035, 0.06, 0.07, 1) if accent else self.COLORS["white"]
        item = DirectButton(
            parent=self.app.aspect2d,
            text=label,
            text_scale=0.030,
            text_fg=foreground,
            text_align=TextNode.ACenter,
            text_pos=(0, -0.010),
            frameSize=(-width / 2, width / 2, -height / 2, height / 2),
            frameColor=frame,
            borderWidth=(0.004, 0.004),
            relief=1,
            pos=pos,
            scale=1,
            command=command,
            pressEffect=True,
        )
        self.ui.append(item)
        return item

    def _build_hud(self) -> None:
        aspect = max(0.72, float(self.app.getAspectRatio()))
        left = -aspect + 0.10
        right = aspect - 0.10
        self.score_text = self._text("SCORE  00000", (left, 0.92), 0.035)
        self.objective_text = self._text("TAGS  00 / 05", (left, 0.85), 0.024, self.COLORS["teal"])
        self.round_text = self._text("ROUND  01 / 03", (0, 0.92), 0.029, self.COLORS["white"], TextNode.ACenter)
        self.time_text = self._text("TIME  45", (right, 0.92), 0.029, self.COLORS["gold"], TextNode.ARight)
        self.accuracy_text = self._text("SCAN ACCURACY  0%", (right, 0.85), 0.022, self.COLORS["muted"], TextNode.ARight)
        self._button("MENU", (right - 0.12, 0, 0.76), 0.25, 0.085, self._toggle_pause)

        # Minimal center reticle.
        self.reticle = self._text("+", (0, -0.035), 0.034, self.COLORS["teal"], TextNode.ACenter)

        left_x = -aspect + 0.31
        pad_y = -0.72
        self._text("MOVE", (left_x, -0.48), 0.018, self.COLORS["muted"], TextNode.ACenter)
        self._button("UP", (left_x, 0, pad_y + 0.15), 0.16, 0.10, lambda: self._touch_move(1, 0))
        self._button("LEFT", (left_x - 0.15, 0, pad_y), 0.16, 0.10, lambda: self._touch_move(0, -1))
        self._button("RIGHT", (left_x + 0.15, 0, pad_y), 0.16, 0.10, lambda: self._touch_move(0, 1))
        self._button("DOWN", (left_x, 0, pad_y - 0.15), 0.16, 0.10, lambda: self._touch_move(-1, 0))

        right_x = aspect - 0.31
        self._text("LOOK / DRAG", (right_x, -0.48), 0.018, self.COLORS["muted"], TextNode.ACenter)
        self.look_drag_area = DirectFrame(
            parent=self.app.aspect2d,
            frameColor=(0, 0, 0, 0),
            frameSize=(0.04, aspect - 0.04, -0.34, 0.72),
            pos=(0, 0, 0),
            relief=0,
        )
        self.look_drag_area.setTransparency(True)
        self.look_drag_area.bind(DGG.B1PRESS, self._begin_look_drag)
        self.look_drag_area.bind(DGG.B1RELEASE, self._end_look_drag)
        self.ui.append(self.look_drag_area)
        self.app.taskMgr.add(self._update_look_drag, "csmobile-look-drag")

        self._button("UP", (right_x, 0, pad_y + 0.15), 0.16, 0.10, lambda: self._look(0, self.LOOK_STEP))
        self._button("LEFT", (right_x - 0.15, 0, pad_y), 0.16, 0.10, lambda: self._look(self.LOOK_STEP, 0))
        self._button("RIGHT", (right_x + 0.15, 0, pad_y), 0.16, 0.10, lambda: self._look(-self.LOOK_STEP, 0))
        self._button("DOWN", (right_x, 0, pad_y - 0.15), 0.16, 0.10, lambda: self._look(0, -self.LOOK_STEP))
        self._button("SCAN", (0, 0, -0.87), 0.34, 0.12, self._scan, accent=True)

        self.status_text = self._text(
            "WASD MOVE  |  ARROWS LOOK  |  SPACE SCAN",
            (0, -0.975), 0.016, self.COLORS["muted"], TextNode.ACenter,
        )
        self._refresh_hud()

    # ------------------------------------------------------------------
    # Touch movement and camera look
    # ------------------------------------------------------------------

    def _touch_move(self, forward: float, strafe: float) -> None:
        if self.paused or self.destroyed or self.session.state != "active":
            return
        self.camera_controller.step_move(forward, strafe, self.world.is_blocked)
        self.camera_controller.update_presentation(1.0 / 60.0)

    def _look(self, yaw: float, pitch: float) -> None:
        if self.paused or self.destroyed:
            return
        self.camera_controller.rotate(yaw, pitch)

    def _begin_look_drag(self, _event=None) -> None:
        if self.paused or self.destroyed:
            return
        self._look_dragging = True
        self._last_look_pointer = None

    def _end_look_drag(self, _event=None) -> None:
        self._look_dragging = False
        self._last_look_pointer = None

    def _update_look_drag(self, task):
        if self.destroyed:
            return task.done
        if not self._look_dragging or self.paused:
            return task.cont
        watcher = self.app.mouseWatcherNode
        if not watcher.hasMouse():
            self._last_look_pointer = None
            return task.cont
        pointer = watcher.getMouse()
        current = (float(pointer.x), float(pointer.y))
        if self._last_look_pointer is not None:
            dx = current[0] - self._last_look_pointer[0]
            dy = current[1] - self._last_look_pointer[1]
            scale = self.look_sensitivity * min(max(self.app.delta_time, 0.0), 0.05)
            self.camera_controller.rotate(-dx * scale, dy * scale)
        self._last_look_pointer = current
        return task.cont

    # ------------------------------------------------------------------
    # Non-combat scan and target logic
    # ------------------------------------------------------------------

    def _find_aimed_target(self):
        direction = Vec3(self.app.camera.getQuat(self.app.render).getForward())
        direction.normalize()
        origin = Vec3(self.camera_controller.position)
        best_target = None
        best_alignment = -1.0
        minimum_alignment = math.cos(math.radians(self.SCAN_ANGLE_DEGREES))
        for target in self.targets:
            if not target["active"]:
                continue
            delta = target["node"].getPos(self.root) - origin
            distance = delta.length()
            if distance <= 0.001 or distance > self.SCAN_MAX_DISTANCE:
                continue
            alignment = direction.dot(delta / distance)
            if alignment >= minimum_alignment and alignment > best_alignment:
                best_target = target
                best_alignment = alignment
        return best_target

    def _update_targeting(self) -> None:
        selected = self._find_aimed_target()
        self.aimed_target = selected
        for target in self.targets:
            highlighted = target["active"] and target is selected
            if highlighted == target["highlighted"]:
                continue
            target["highlighted"] = highlighted
            if highlighted:
                target["node"].setColorScale(0.70, 1.22, 1.28, 1.0)
            else:
                target["node"].clearColorScale()

    def _scan(self) -> None:
        if self.paused or self.destroyed or self.session.state != "active":
            return
        if self.elapsed - self.last_scan_time < self.SCAN_COOLDOWN:
            return
        self.last_scan_time = self.elapsed
        self.session.record_scan()

        best_target = self._find_aimed_target()

        if best_target is None:
            self.status_text.setText("NO DRONE IN SCAN FIELD")
            self._refresh_hud()
            return

        self._tag_target(best_target)

    def _tag_target(self, target: dict[str, Any]) -> None:
        if not target["active"] or self.session.state != "active":
            return
        target["active"] = False
        target["highlighted"] = False
        target["node"].clearColorScale()
        target["node"].hide()
        points = self.session.record_tag()
        self.scan_feedback_until = self.elapsed + 0.45
        self.status_text.setText("SCAN COMPLETE  /  +%03d" % points)
        self._refresh_hud()
        self._schedule_respawn(target)

    def _schedule_respawn(self, target: dict[str, Any]) -> None:
        task_name = "csmobile-scan-respawn-%d" % target["id"]
        if task_name in self.respawn_tasks:
            self.app.taskMgr.remove(task_name)
        self.respawn_tasks.add(task_name)

        def respawn(task):
            self.respawn_tasks.discard(task_name)
            if self.destroyed or self.session.state in ("won", "failed"):
                return task.done
            x = random.uniform(-8.8, 8.8)
            y = random.uniform(2.2, 9.2)
            target["base"] = (x, y)
            target["node"].setPos(x, y, 2.3)
            target["node"].show()
            target["active"] = True
            return task.done

        self.app.taskMgr.doMethodLater(1.1, respawn, task_name)

    def _refresh_hud(self) -> None:
        snap = self.session.snapshot()
        self.score_text.setText("SCORE  %05d" % snap.score)
        self.objective_text.setText("TAGS  %02d / %02d" % (snap.tags_in_round, snap.round_goal))
        self.round_text.setText("ROUND  %02d / %02d" % (snap.round_number, snap.round_count))
        if snap.state == "intermission":
            self.time_text.setText("NEXT ROUND  %d" % math.ceil(self.session.intermission_left))
        else:
            self.time_text.setText("TIME  %02d" % math.ceil(snap.time_left))
        self.accuracy_text.setText("SCAN ACCURACY  %d%%" % round(snap.accuracy))

    # ------------------------------------------------------------------
    # Main update and session results
    # ------------------------------------------------------------------

    def _update_keyboard(self, dt: float) -> None:
        if self.paused:
            return
        input_state = self.app.input
        forward_axis = float(input_state.is_held("forward")) - float(input_state.is_held("backward"))
        strafe_axis = float(input_state.is_held("right")) - float(input_state.is_held("left"))
        yaw_axis = float(input_state.is_held("look_right")) - float(input_state.is_held("look_left"))
        pitch_axis = float(input_state.is_held("look_up")) - float(input_state.is_held("look_down"))
        self.camera_controller.move(forward_axis, strafe_axis, dt, self.world.is_blocked)
        if yaw_axis or pitch_axis:
            self.camera_controller.rotate(yaw_axis * 110.0 * dt, pitch_axis * 85.0 * dt)
        self.camera_controller.update_presentation(dt)

    def _update(self, task):
        if self.destroyed:
            return task.done
        dt = min(max(float(self.app.delta_time), 0.0), 0.05)
        if self.paused:
            return task.cont

        self.elapsed += dt
        self._update_keyboard(dt)
        self.entities.update(dt)
        self._update_targeting()
        if self.elapsed <= self.scan_feedback_until:
            self.reticle.setFg(self.COLORS["gold"])
        else:
            self.reticle.setFg(self.COLORS["teal"])

        previous_state = self.session.state
        previous_round = self.session.round_number
        snapshot = self.session.update(dt)
        if snapshot.round_number != previous_round and snapshot.state == "active":
            self.status_text.setText("ROUND %02d  /  NEW SCAN OBJECTIVES" % snapshot.round_number)
        if snapshot.state != previous_state or int(snapshot.time_left) != int(self._last_displayed_time):
            self._last_displayed_time = int(snapshot.time_left)
            self._refresh_hud()

        if snapshot.state in ("won", "failed") and not self.session_recorded:
            self._finish_session(snapshot.state == "won")
        return task.cont

    def _finish_session(self, completed: bool) -> None:
        self.paused = True
        if not self.session_recorded:
            self.session_recorded = True
            self.app.profile_data = self.app.profile_store.record_session(
                self.app.profile_data,
                self.session.score,
                completed,
            )
        snap = self.session.snapshot()
        self._show_result_overlay(completed, snap)

    def _show_result_overlay(self, completed: bool, snap) -> None:
        title = "TRAINING COMPLETE" if completed else "TIME EXPIRED"
        subtitle = "All rounds cleared" if completed else "Try again and scan more drones"
        panel = DirectFrame(
            parent=self.app.aspect2d,
            frameColor=(0.012, 0.030, 0.040, 0.96),
            frameSize=(-0.54, 0.54, -0.40, 0.40),
            pos=(0, 0, 0),
            relief=1,
        )
        self.result_ui.append(panel)
        for text, pos, scale, color in (
            (title, (0, 0.23), 0.052, self.COLORS["gold"] if completed else self.COLORS["white"]),
            (subtitle, (0, 0.13), 0.025, self.COLORS["muted"]),
            ("SCORE  %05d" % snap.score, (0, 0.02), 0.040, self.COLORS["white"]),
            ("TAGS  %02d     ACCURACY  %d%%" % (snap.tags, round(snap.accuracy)), (0, -0.07), 0.025, self.COLORS["teal"]),
            ("BEST COMBO  %02d" % self.session.best_combo, (0, -0.14), 0.023, self.COLORS["muted"]),
        ):
            item = OnscreenText(
                text=text, pos=pos, scale=scale, fg=color,
                align=TextNode.ACenter, parent=self.app.aspect2d,
            )
            self.result_ui.append(item)

        again = DirectButton(
            parent=self.app.aspect2d, text="PLAY AGAIN", text_scale=0.034,
            text_fg=(0.035, 0.06, 0.07, 1), text_pos=(0, -0.012),
            frameSize=(-0.20, 0.20, -0.055, 0.055),
            frameColor=(0.73, 0.48, 0.20, 1), pos=(-0.23, 0, -0.27),
            scale=1, command=self._restart_session, pressEffect=True,
        )
        menu = DirectButton(
            parent=self.app.aspect2d, text="MAIN MENU", text_scale=0.034,
            text_fg=self.COLORS["white"], text_pos=(0, -0.012),
            frameSize=(-0.20, 0.20, -0.055, 0.055),
            frameColor=(0.075, 0.13, 0.16, 1), pos=(0.23, 0, -0.27),
            scale=1, command=self.app._return_to_menu, pressEffect=True,
        )
        self.result_ui.extend((again, menu))

    def _clear_result_overlay(self) -> None:
        for item in self.result_ui:
            item.destroy()
        self.result_ui.clear()

    def _restart_session(self) -> None:
        self._clear_result_overlay()
        for task_name in tuple(self.respawn_tasks):
            self.app.taskMgr.remove(task_name)
        self.respawn_tasks.clear()
        for target in self.targets:
            target["active"] = True
            target["node"].show()
        self.session.reset()
        self.session.start()
        self.session_recorded = False
        self.paused = False
        self.last_scan_time = -10.0
        self.camera_controller.position = Vec3(0.0, -9.0, 1.70)
        self.camera_controller.yaw = 0.0
        self.camera_controller.pitch = 0.0
        self.camera_controller.update_presentation(1.0 / 60.0)
        self._refresh_hud()
        self.status_text.setText("ROUND 01  /  FIND AND SCAN DRONES")

    # ------------------------------------------------------------------
    # Pause and overlay
    # ------------------------------------------------------------------

    def _toggle_pause(self) -> None:
        if self.destroyed or self.session.state in ("won", "failed"):
            return
        if self.paused:
            self._close_pause()
        else:
            self._open_pause()

    def _open_pause(self) -> None:
        if getattr(self, "pause_panel", None) is not None:
            return
        self.paused = True
        self._end_look_drag()
        self.app.input.clear()
        self.pause_panel = DirectFrame(
            parent=self.app.aspect2d, frameColor=(0.012, 0.030, 0.040, 0.94),
            frameSize=(-0.46, 0.46, -0.34, 0.34), pos=(0, 0, 0), relief=1,
        )
        self.pause_title = OnscreenText(
            text="PAUSED", pos=(0, 0.19), scale=0.065,
            fg=self.COLORS["white"], align=TextNode.ACenter, parent=self.app.aspect2d,
        )
        self.pause_hint = OnscreenText(
            text="Training session paused", pos=(0, 0.08), scale=0.028,
            fg=self.COLORS["muted"], align=TextNode.ACenter, parent=self.app.aspect2d,
        )
        self.pause_resume = DirectButton(
            parent=self.app.aspect2d, text="RESUME", text_scale=0.04,
            text_fg=(0.03, 0.06, 0.07, 1), text_pos=(0, -0.012),
            frameSize=(-0.22, 0.22, -0.06, 0.06),
            frameColor=(0.73, 0.48, 0.20, 1), pos=(0, 0, -0.06),
            scale=1, command=self._close_pause, pressEffect=True,
        )
        self.pause_menu = DirectButton(
            parent=self.app.aspect2d, text="MAIN MENU", text_scale=0.034,
            text_fg=self.COLORS["white"], text_pos=(0, -0.012),
            frameSize=(-0.22, 0.22, -0.06, 0.06),
            frameColor=(0.075, 0.13, 0.16, 1), pos=(0, 0, -0.22),
            scale=1, command=self.app._return_to_menu, pressEffect=True,
        )

    def _close_pause(self) -> None:
        self.paused = False
        for name in ("pause_panel", "pause_title", "pause_hint", "pause_resume", "pause_menu"):
            item = getattr(self, name, None)
            if item is not None:
                item.destroy()
                setattr(self, name, None)

    # ------------------------------------------------------------------
    # Cleanup
    # ------------------------------------------------------------------

    def destroy(self) -> None:
        if self.destroyed:
            return
        self.destroyed = True
        self.paused = True
        self.app.taskMgr.remove("csmobile-fps-update")
        self.app.taskMgr.remove("csmobile-look-drag")
        self._end_look_drag()
        for task_name in tuple(self.respawn_tasks):
            self.app.taskMgr.remove(task_name)
        self.respawn_tasks.clear()
        self.app.optimizer.remove_quality_listener(self._apply_quality_level)
        self.app.input.clear()
        for key, _action in self._active_keys:
            self.app.ignore(key)
            self.app.ignore(key + "-up")
        for key in self._action_keys:
            self.app.ignore(key)
        self._close_pause()
        self._clear_result_overlay()
        for item in self.ui:
            item.destroy()
        self.ui.clear()
        self.entities.clear(remove_nodes=False)
        if hasattr(self, "viewmodel") and not self.viewmodel.isEmpty():
            self.viewmodel.removeNode()
        self.app.scenes.remove("gameplay")
