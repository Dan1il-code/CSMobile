"""CSMobile arcade arena gameplay: touch controls and abstract energy-pulse targets."""
from __future__ import annotations

import math
import random

from direct.gui.DirectGui import DirectButton
from direct.gui.OnscreenText import OnscreenText
from direct.gui import DirectGuiGlobals as DGG
from panda3d.core import AmbientLight, DirectionalLight, TextNode, Vec3, Vec4


class CSMobileGame:
    """A non-realistic target arena built from original procedural geometry."""

    def __init__(self, app):
        self.app = app
        self.root = app.render.attachNewNode("csmobile-gameplay")
        self.elapsed = 0.0
        self.score = 0
        self.health = 100
        self.yaw = 0.0
        self.move_flags = set()
        self.projectiles = []
        self.targets = []
        self.ui = []
        self._lighting()
        self._arena()
        self.player = self._make_player()
        self._make_targets()
        self._make_hud()
        self._bind_keyboard()
        self.app.taskMgr.add(self._update, "csmobile-gameplay-update")

    def _box(self, parent, name, pos, scale, color):
        node = self.app.loader.loadModel("models/box")
        node.setName(name)
        node.reparentTo(parent)
        node.setPos(*pos)
        node.setScale(*scale)
        node.setColor(*color)
        return node

    def _sphere(self, parent, name, pos, scale, color):
        node = self.app.loader.loadModel("models/misc/sphere")
        node.setName(name)
        node.reparentTo(parent)
        node.setPos(*pos)
        node.setScale(*scale)
        node.setColor(*color)
        return node

    def _lighting(self):
        ambient = AmbientLight("arena-ambient")
        ambient.setColor(Vec4(0.52, 0.57, 0.59, 1))
        self.root.setLight(self.root.attachNewNode(ambient))
        sun = DirectionalLight("arena-key")
        sun.setColor(Vec4(0.95, 0.88, 0.72, 1))
        sun_node = self.root.attachNewNode(sun)
        sun_node.setHpr(-35, -55, 0)
        self.root.setLight(sun_node)

    def _arena(self):
        self._box(self.root, "arena-floor", (0, 0, -0.25), (12, 12, 0.25), (0.12, 0.16, 0.17, 1))
        for x in (-12, 12):
            self._box(self.root, "arena-side-wall", (x, 0, 2), (0.25, 12, 2.25), (0.16, 0.21, 0.22, 1))
        for y in (-12, 12):
            self._box(self.root, "arena-end-wall", (0, y, 2), (12, 0.25, 2.25), (0.16, 0.21, 0.22, 1))
        for x, y in [(-5, -4), (5, -4), (-5, 5), (5, 5), (0, 7)]:
            self._box(self.root, "cover-block", (x, y, 0.85), (1.0, 0.8, 0.85), (0.25, 0.30, 0.29, 1))
        for x in (-9, -6, -3, 0, 3, 6, 9):
            self._box(self.root, "floor-mark", (x, 0, 0.012), (0.025, 10, 0.01), (0.34, 0.39, 0.36, 1))

    def _make_player(self):
        root = self.root.attachNewNode("player")
        self._box(root, "player-body", (0, 0, 1.0), (0.42, 0.32, 0.58), (0.20, 0.29, 0.27, 1))
        self._sphere(root, "player-head", (0, 0, 1.78), (0.28, 0.27, 0.31), (0.66, 0.52, 0.39, 1))
        self._sphere(root, "player-helmet", (0, 0.02, 2.0), (0.32, 0.30, 0.16), (0.08, 0.12, 0.12, 1))
        for side in (-1, 1):
            self._box(root, "player-leg", (side * 0.20, 0, 0.36), (0.17, 0.20, 0.38), (0.10, 0.14, 0.14, 1))
        root.setPos(0, -7, 0)
        return root

    def _make_targets(self):
        positions = [(-6, 1), (-2, 5), (3, 3), (7, 0), (1, 9)]
        for index, (x, y) in enumerate(positions):
            node = self.root.attachNewNode("training-drone-%d" % index)
            self._sphere(node, "drone-core", (0, 0, 0), (0.42, 0.42, 0.42), (0.18, 0.82, 0.78, 1))
            self._sphere(node, "drone-eye", (0, -0.35, 0.05), (0.14, 0.08, 0.14), (0.95, 0.72, 0.30, 1))
            self._box(node, "drone-wing-left", (-0.55, 0, 0), (0.22, 0.12, 0.07), (0.30, 0.43, 0.44, 1))
            self._box(node, "drone-wing-right", (0.55, 0, 0), (0.22, 0.12, 0.07), (0.30, 0.43, 0.44, 1))
            node.setPos(x, y, 1.8 + (index % 2) * 0.5)
            self.targets.append({"node": node, "base": (x, y), "phase": index * 1.4, "active": True})

    def _label(self, text, pos, scale, color=(0.93, 0.95, 0.92, 1), align=TextNode.ALeft):
        item = OnscreenText(text=text, pos=pos, scale=scale, fg=color, align=align, mayChange=True)
        self.ui.append(item)
        return item

    def _button(self, text, pos, command, scale=0.052):
        button = DirectButton(
            text=text, pos=pos, scale=scale, command=command,
            frameColor=(0.13, 0.21, 0.22, 0.92),
            text_fg=(0.95, 0.92, 0.82, 1),
            relief=1, borderWidth=(0.008, 0.008),
        )
        self.ui.append(button)
        return button

    def _make_hud(self):
        self.hud = self._label("SCORE  000   |   HEALTH  100", (-1.25, 0.91), 0.045)
        self._label("TRAINING ARENA  /  DTGE", (-1.24, 0.84), 0.025, (0.62, 0.75, 0.72, 1))
        self._label("MOVE", (-1.19, -0.53), 0.025, (0.78, 0.84, 0.80, 1))
        self._button("▲", (-1.03, 0, -0.64), lambda: self._move(0.75, 0))
        self._button("▼", (-1.03, 0, -0.88), lambda: self._move(-0.75, 0))
        self._button("◀", (-1.22, 0, -0.76), lambda: self._move(0, -0.75))
        self._button("▶", (-0.84, 0, -0.76), lambda: self._move(0, 0.75))
        self._button("⟲", (0.75, 0, -0.76), lambda: self._turn(12))
        self._button("⟳", (0.98, 0, -0.76), lambda: self._turn(-12))
        self._button("PULSE", (0.86, 0, -0.53), self._fire, 0.065)
        self._button("MENU", (1.12, 0, 0.88), self.app._return_to_menu, 0.038)
        self._label("Tap arrows to move • turn to aim • PULSE to tag drones", (-0.25, -0.94), 0.023, (0.65, 0.73, 0.70, 1), TextNode.ACenter)

    def _bind_keyboard(self):
        self.app.accept("w", self._move, [0.6, 0])
        self.app.accept("s", self._move, [-0.6, 0])
        self.app.accept("a", self._move, [0, -0.6])
        self.app.accept("d", self._move, [0, 0.6])
        self.app.accept("q", self._turn, [10])
        self.app.accept("e", self._turn, [-10])
        self.app.accept("space", self._fire)

    def _move(self, forward, strafe):
        angle = math.radians(self.yaw)
        dx = math.sin(angle) * forward + math.cos(angle) * strafe
        dy = math.cos(angle) * forward - math.sin(angle) * strafe
        x, y, z = self.player.getPos()
        self.player.setPos(max(-10.5, min(10.5, x + dx)), max(-10.5, min(10.5, y + dy)), z)

    def _turn(self, amount):
        self.yaw = (self.yaw + amount) % 360
        self.player.setH(self.yaw)

    def _fire(self):
        direction = self.player.getQuat(self.root).getForward()
        start = self.player.getPos(self.root) + direction * 0.8 + Vec3(0, 0, 1.3)
        pulse = self._sphere(self.root, "energy-pulse", start, (0.13, 0.13, 0.13), (0.30, 0.95, 1.0, 1))
        self.projectiles.append({"node": pulse, "direction": direction, "life": 1.2})

    def _update(self, task):
        dt = min(self.app.delta_time, 0.05)
        self.elapsed += dt
        px, py, _ = self.player.getPos()
        angle = math.radians(self.yaw)
        forward = (math.sin(angle), math.cos(angle))
        self.app.camera.setPos(px - forward[0] * 8, py - forward[1] * 8, 4.8)
        self.app.camera.lookAt(px, py + 1.2, 1.25)

        for target in self.targets:
            if target["active"]:
                x, y = target["base"]
                target["node"].setZ(1.8 + 0.5 * math.sin(self.elapsed * 1.7 + target["phase"]))
                target["node"].setH(self.elapsed * 35 + target["phase"] * 20)

        for pulse in list(self.projectiles):
            node = pulse["node"]
            node.setPos(node.getPos() + pulse["direction"] * (18 * dt))
            pulse["life"] -= dt
            hit = None
            for target in self.targets:
                if target["active"] and (target["node"].getPos(self.root) - node.getPos(self.root)).length() < 0.72:
                    hit = target
                    break
            if hit:
                hit["active"] = False
                hit["node"].hide()
                self.score += 100
                self.hud.setText("SCORE  %03d   |   HEALTH  %03d" % (self.score, self.health))
                self._respawn_target(hit)
                pulse["life"] = 0
            if pulse["life"] <= 0:
                node.removeNode()
                self.projectiles.remove(pulse)
        return task.cont

    def _respawn_target(self, target):
        def respawn(task):
            x = random.uniform(-8, 8)
            y = random.uniform(-1, 9)
            target["base"] = (x, y)
            target["node"].setPos(x, y, 2)
            target["node"].show()
            target["active"] = True
            return task.done
        self.app.taskMgr.doMethodLater(1.0, respawn, "respawn-training-drone-%d" % id(target))

    def destroy(self):
        self.app.taskMgr.remove("csmobile-gameplay-update")
        for key in ("w", "s", "a", "d", "q", "e", "space"):
            self.app.ignore(key)
        for item in self.ui:
            item.destroy()
        for pulse in self.projectiles:
            pulse["node"].removeNode()
        self.root.removeNode()
