"""DTGE application base class and runtime services."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from direct.showbase.ShowBase import ShowBase
from direct.showbase.ShowBaseGlobal import globalClock
from panda3d.core import WindowProperties

from .assets import AssetManager
from .audio import DTGEAudioManager
from .clock import DTGEClock
from .graphics import DTGEGraphicsSettings
from .input import DTGEInput
from .scenes import DTGESceneManager


@dataclass(frozen=True)
class DTGEConfig:
    title: str = "DTGE Application"
    background: tuple[float, float, float, float] = (0.035, 0.052, 0.057, 1.0)
    window_type: str | None = None
    show_frame_rate: bool = False
    max_frame_delta: float = 0.1


class DTGEApplication(ShowBase):
    """Common Panda3D runtime used by CSMobile and future DTGE projects."""

    ENGINE_NAME = "DTGE"
    ENGINE_VERSION = "0.3.0"

    def __init__(self, config: DTGEConfig | None = None) -> None:
        self.dtge_config = config or DTGEConfig()
        super().__init__(windowType=self.dtge_config.window_type)
        self.disableMouse()

        if self.win is not None:
            window_properties = WindowProperties()
            window_properties.setTitle(self.dtge_config.title)
            self.win.requestProperties(window_properties)

        self.setBackgroundColor(*self.dtge_config.background)
        self.project_root = Path(__file__).resolve().parents[2]
        self.assets = AssetManager(self.project_root)
        self.clock = DTGEClock(self.dtge_config.max_frame_delta)
        self.input = DTGEInput(self)
        self.audio = DTGEAudioManager(self.loader, self.assets)
        self.scenes = DTGESceneManager(self.render)
        self.graphics = DTGEGraphicsSettings(show_fps=self.dtge_config.show_frame_rate)
        self.graphics.apply(self)

        self.elapsed_time = 0.0
        self.delta_time = 0.0
        self.fps = 0.0
        self._dtge_update_callbacks: list[Callable[[float], None]] = []
        self.taskMgr.add(self._dtge_tick, "dtge-runtime-tick")

    def add_update(self, callback: Callable[[float], None]) -> None:
        """Register a callback that receives frame delta time in seconds."""
        if callback not in self._dtge_update_callbacks:
            self._dtge_update_callbacks.append(callback)

    def remove_update(self, callback: Callable[[float], None]) -> None:
        if callback in self._dtge_update_callbacks:
            self._dtge_update_callbacks.remove(callback)

    def _dtge_tick(self, task):
        snapshot = self.clock.tick(globalClock.getDt())
        self.delta_time = snapshot.delta_time
        self.elapsed_time = snapshot.elapsed_time
        self.fps = snapshot.fps
        for callback in tuple(self._dtge_update_callbacks):
            callback(self.delta_time)
        return task.cont

    def destroy(self) -> None:
        """Release DTGE systems before destroying Panda3D."""
        self.input.destroy()
        self.audio.destroy()
        self.scenes.clear()
        self._dtge_update_callbacks.clear()
        self.taskMgr.remove("dtge-runtime-tick")
        super().destroy()
