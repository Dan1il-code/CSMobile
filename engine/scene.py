"""Minimal procedural Panda3D scene used to verify the engine startup."""
from __future__ import annotations

from direct.showbase.ShowBase import ShowBase
from panda3d.core import AmbientLight, DirectionalLight, Vec4


class CSMobileScene(ShowBase):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("CSMobile | Panda3D")
        self.setBackgroundColor(0.055, 0.075, 0.08, 1)
        self.disableMouse()
        self.camera.setPos(0, -18, 7)
        self.camera.lookAt(0, 0, 1)

        ambient = AmbientLight("ambient")
        ambient.setColor(Vec4(0.55, 0.58, 0.52, 1))
        ambient_node = self.render.attachNewNode(ambient)
        self.render.setLight(ambient_node)

        key_light = DirectionalLight("key-light")
        key_light.setColor(Vec4(0.95, 0.82, 0.62, 1))
        key_node = self.render.attachNewNode(key_light)
        key_node.setHpr(-35, -55, 0)
        self.render.setLight(key_node)

        self._build_test_environment()
        self._init_pygame_input()
        self.taskMgr.add(self._poll_controller, "poll-pygame-controller")

    def _build_test_environment(self) -> None:
        floor = self.loader.loadModel("models/box")
        floor.reparentTo(self.render)
        floor.setScale(18, 18, 0.15)
        floor.setPos(0, 0, -0.3)
        floor.setColor(0.16, 0.21, 0.20, 1)

        for index in range(7):
            block = self.loader.loadModel("models/box")
            block.reparentTo(self.render)
            block.setScale(0.7 + (index % 3) * 0.25, 0.8, 1.0 + (index % 2) * 0.5)
            block.setPos(-6 + index * 2, 2 + (index % 2) * 1.5, 0.7)
            block.setColor(0.25, 0.31 + index * 0.015, 0.29, 1)

    def _init_pygame_input(self) -> None:
        self.pygame = None
        try:
            import pygame
            pygame.joystick.init()
            self.pygame = pygame
            print(f"[CSMobile] Pygame controller support: {pygame.joystick.get_count()} device(s)")
        except (ImportError, RuntimeError) as exc:
            print(f"[CSMobile] Pygame input unavailable: {exc}")

    def _poll_controller(self, task):
        if self.pygame is not None:
            try:
                self.pygame.event.pump()
            except self.pygame.error:
                pass
        return task.cont


if __name__ == "__main__":
    CSMobileScene().run()
