"""CSMobile menu scene: procedural character, orbit camera and touch UI."""
from __future__ import annotations

import math

from direct.gui.DirectGui import DirectButton
from direct.gui.OnscreenText import OnscreenText
from engine.dtge import DTGEApplication, DTGEConfig
from panda3d.core import (
    AmbientLight,
    DirectionalLight,
    TextNode,
    Vec4,
    WindowProperties,
)


class CSMobileScene(DTGEApplication):
    """Android-ready Panda3D menu scene using only built-in geometry."""

    def __init__(self) -> None:
        super().__init__(DTGEConfig(title="CSMobile", background=(0.035, 0.052, 0.057, 1)))

        props = WindowProperties()
        props.setTitle("CSMobile")
        self.win.requestProperties(props)

        self.elapsed = 0.0
        self.notice: OnscreenText | None = None
        self._show_boot_splash()

        self._setup_lighting()
        self._build_environment()
        self.character = self._build_character()
        self._build_interface()
        self.taskMgr.add(self._animate_scene, "csmobile-menu-animation")
        self.taskMgr.doMethodLater(1.25, self._hide_boot_splash, "dtge-hide-boot-splash")

    def _show_boot_splash(self) -> None:
        self.boot_splash = OnscreenText(text="CSMOBILE\\n\\nDTGE / DAN1IL TEAM GAME ENGINE\\nINITIALIZING", pos=(0, 0.05), scale=0.055, fg=(0.91, 0.72, 0.36, 1), align=TextNode.ACenter, mayChange=False)

    def _hide_boot_splash(self, task):
        if self.boot_splash is not None:
            self.boot_splash.destroy()
            self.boot_splash = None
        return task.done

    def _setup_lighting(self) -> None:
        ambient = AmbientLight("menu-ambient")
        ambient.setColor(Vec4(0.42, 0.48, 0.46, 1))
        self.render.setLight(self.render.attachNewNode(ambient))

        key = DirectionalLight("menu-key")
        key.setColor(Vec4(0.95, 0.82, 0.62, 1))
        key_node = self.render.attachNewNode(key)
        key_node.setHpr(-32, -48, 0)
        self.render.setLight(key_node)

        rim = DirectionalLight("menu-rim")
        rim.setColor(Vec4(0.22, 0.48, 0.50, 1))
        rim_node = self.render.attachNewNode(rim)
        rim_node.setHpr(145, -15, 0)
        self.render.setLight(rim_node)

    def _box(self, parent, name: str, pos, scale, color, hpr=(0, 0, 0)):
        node = self.loader.loadModel("models/box")
        node.setName(name)
        node.reparentTo(parent)
        node.setPos(*pos)
        node.setScale(*scale)
        node.setHpr(*hpr)
        node.setColor(*color)
        return node

    def _sphere(self, parent, name: str, pos, scale, color):
        node = self.loader.loadModel("models/misc/sphere")
        node.setName(name)
        node.reparentTo(parent)
        node.setPos(*pos)
        node.setScale(*scale)
        node.setColor(*color)
        return node

    def _build_environment(self) -> None:
        self._box(self.render, "stage-floor", (0, 0, -0.22), (14, 14, 0.22), (0.105, 0.145, 0.15, 1))
        self._box(self.render, "rear-wall", (0, 4.3, 3.0), (8, 0.22, 3.2), (0.075, 0.105, 0.11, 1))
        self._box(self.render, "left-wall", (-5.2, 0.8, 2.2), (0.22, 3.4, 2.4), (0.09, 0.13, 0.14, 1))
        self._box(self.render, "right-wall", (5.2, 0.8, 2.2), (0.22, 3.4, 2.4), (0.09, 0.13, 0.14, 1))

        # Architectural panels and warm accent strips create depth without external assets.
        for x in (-4.2, -2.8, 2.8, 4.2):
            self._box(self.render, "wall-panel", (x, 4.03, 2.7), (0.42, 0.08, 2.1), (0.13, 0.18, 0.18, 1))
        self._box(self.render, "accent-strip", (-3.5, 3.91, 1.1), (1.1, 0.035, 0.025), (0.78, 0.49, 0.16, 1))
        self._box(self.render, "accent-strip", (3.5, 3.91, 1.1), (1.1, 0.035, 0.025), (0.78, 0.49, 0.16, 1))

        for x in (-3.7, 3.7):
            self._box(self.render, "floor-light", (x, -0.2, 0.015), (0.035, 5.2, 0.012), (0.55, 0.37, 0.13, 1))

    def _build_character(self):
        root = self.render.attachNewNode("menu-character")
        cloth = (0.20, 0.27, 0.25, 1)
        dark = (0.075, 0.10, 0.105, 1)
        trim = (0.48, 0.43, 0.31, 1)
        skin = (0.56, 0.43, 0.33, 1)

        # Original, stylized non-combat character assembled from primitive meshes.
        self._box(root, "torso", (0, 0, 1.62), (0.47, 0.30, 0.66), cloth)
        self._box(root, "vest-front", (0, -0.315, 1.68), (0.34, 0.045, 0.43), dark)
        self._box(root, "belt", (0, -0.01, 1.12), (0.43, 0.32, 0.09), trim)
        self._sphere(root, "neck", (0, 0, 2.27), (0.16, 0.15, 0.17), skin)
        self._sphere(root, "head", (0, -0.015, 2.52), (0.27, 0.25, 0.34), skin)
        self._sphere(root, "helmet", (0, 0.015, 2.75), (0.31, 0.29, 0.17), dark)
        self._box(root, "helmet-band", (0, -0.25, 2.72), (0.24, 0.025, 0.035), trim)

        # Shoulder, arm and glove shapes are deliberately simple and unarmed.
        for side in (-1, 1):
            self._sphere(root, "shoulder", (side * 0.53, 0, 2.03), (0.22, 0.25, 0.22), dark)
            self._box(root, "upper-arm", (side * 0.62, -0.01, 1.73), (0.17, 0.19, 0.39), cloth,
                      hpr=(0, 0, side * -7))
            self._sphere(root, "glove", (side * 0.66, -0.02, 1.31), (0.16, 0.16, 0.15), dark)
            self._box(root, "thigh", (side * 0.23, 0.015, 0.83), (0.20, 0.23, 0.43), dark)
            self._box(root, "boot", (side * 0.23, -0.12, 0.18), (0.22, 0.36, 0.15), trim)

        self._box(root, "backpack", (0, 0.34, 1.73), (0.34, 0.20, 0.48), dark)
        self._box(root, "chest-patch", (0.18, -0.365, 1.85), (0.10, 0.018, 0.07), trim)
        root.setPos(0.75, 0.15, 0)
        return root

    def _build_interface(self) -> None:
        OnscreenText(
            text="CSMOBILE",
            pos=(-1.22, 0.88),
            scale=0.075,
            fg=(0.91, 0.68, 0.29, 1),
            align=TextNode.ALeft,
            mayChange=False,
        )
        OnscreenText(
            text="TACTICAL  /  MOBILE",
            pos=(-1.215, 0.81),
            scale=0.025,
            fg=(0.65, 0.72, 0.69, 1),
            align=TextNode.ALeft,
            mayChange=False,
        )
        OnscreenText(
            text="READY FOR THE NEXT ROUND",
            pos=(-1.22, 0.23),
            scale=0.043,
            fg=(0.92, 0.94, 0.90, 1),
            align=TextNode.ALeft,
            mayChange=False,
        )
        OnscreenText(
            text="MENU BUILD  /  LOCAL PROFILE",
            pos=(-1.21, 0.16),
            scale=0.022,
            fg=(0.60, 0.68, 0.65, 1),
            align=TextNode.ALeft,
            mayChange=False,
        )

        button_style = {
            "scale": 0.047,
            "text_fg": (0.08, 0.10, 0.10, 1),
            "frameColor": (0.84, 0.62, 0.27, 1),
            "relief": 1,
            "borderWidth": (0.012, 0.012),
            "textMayChange": False,
        }
        DirectButton(
            text="PLAY",
            pos=(-0.91, 0, -0.12),
            command=self._show_notice,
            extraArgs=["The game scene will be connected in a later update."],
            **button_style,
        )
        DirectButton(
            text="PROFILE",
            pos=(-0.91, 0, -0.27),
            command=self._show_notice,
            extraArgs=["Local profile settings are available in the web menu."],
            **button_style,
        )
        DirectButton(
            text="COLLECTION",
            pos=(-0.91, 0, -0.42),
            command=self._show_notice,
            extraArgs=["The collection section is not connected yet."],
            **button_style,
        )
        OnscreenText(
            text="CSMOBILE  |  INDEPENDENT PROJECT",
            pos=(-1.22, -0.93),
            scale=0.022,
            fg=(0.48, 0.57, 0.55, 1),
            align=TextNode.ALeft,
            mayChange=False,
        )
        OnscreenText(
            text="PYTHON 3.13  •  PANDA3D",
            pos=(1.22, -0.93),
            scale=0.022,
            fg=(0.48, 0.57, 0.55, 1),
            align=TextNode.ARight,
            mayChange=False,
        )

    def _show_notice(self, message: str) -> None:
        if self.notice is not None:
            self.notice.destroy()
        self.notice = OnscreenText(
            text=message,
            pos=(0, -0.78),
            scale=0.028,
            fg=(0.96, 0.80, 0.48, 1),
            align=TextNode.ACenter,
            mayChange=False,
        )
        self.taskMgr.doMethodLater(2.5, self._clear_notice, "clear-menu-notice")

    def _clear_notice(self, task):
        if self.notice is not None:
            self.notice.destroy()
            self.notice = None
        return task.done

    def _animate_scene(self, task):
        dt = self.delta_time
        self.elapsed += min(dt, 0.05)
        self.character.setH(math.sin(self.elapsed * 0.38) * 5.0)
        self.character.setZ(math.sin(self.elapsed * 1.2) * 0.018)

        camera_angle = math.sin(self.elapsed * 0.18) * 0.045
        self.camera.setPos(
            math.sin(camera_angle) * 0.65,
            -10.5,
            3.05 + math.sin(self.elapsed * 0.32) * 0.08,
        )
        self.camera.lookAt(0.25, 0.1, 1.55)
        return task.cont


if __name__ == "__main__":
    CSMobileScene().run()
