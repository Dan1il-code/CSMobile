"""DTGE application base class and runtime services."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from direct.showbase.ShowBase import ShowBase
from direct.showbase.ShowBaseGlobal import globalClock
from panda3d.core import Camera, PerspectiveLens, WindowProperties

from .assets import AssetManager
from .audio import DTGEAudioManager
from .clock import DTGEClock
from .graphics import DTGEGraphicsSettings
from .input import DTGEInput
from .optimization import DTGEOptimizer
from .profile import DTGEProfileStore
from .rt import DTGERayTracing
from .scenes import DTGESceneManager


@dataclass(frozen=True)
class DTGEConfig:
    title: str = "DTGE Application"
    background: tuple[float, float, float, float] = (0.035, 0.052, 0.057, 1.0)
    window_type: str | None = None
    show_frame_rate: bool = False
    max_frame_delta: float = 0.1
    target_fps: int = 60
    adaptive_quality: bool = True


class DTGEApplication(ShowBase):
    """Common Panda3D runtime used by CSMobile and future DTGE projects."""

    ENGINE_NAME = "DTGE"
    ENGINE_VERSION = "0.4.0"

    def __init__(self, config: DTGEConfig | None = None) -> None:
        self.dtge_config = config or DTGEConfig()
        super().__init__(windowType=self.dtge_config.window_type)
        self.disableMouse()

        # Panda3D's "none" window type omits the normal display camera.
        # Create a minimal camera so gameplay logic can be smoke-tested
        # without an X server, monitor, or GPU.
        if getattr(self, "camera", None) is None:
            headless_camera = Camera("dtge-headless-camera")
            headless_lens = PerspectiveLens()
            headless_camera.setLens(headless_lens)
            self.camera = self.render.attachNewNode(headless_camera)
            self.cam = self.camera
            self.camLens = headless_lens

        if self.win is not None:
            window_properties = WindowProperties()
            window_properties.setTitle(self.dtge_config.title)
            self.win.requestProperties(window_properties)

        self.setBackgroundColor(*self.dtge_config.background)
        self.project_root = Path(__file__).resolve().parents[2]
        self.assets = AssetManager(self.project_root)
        self.profile_store = DTGEProfileStore()
        self.profile_data = self.profile_store.load()
        saved_settings = self.profile_data["settings"]

        self.clock = DTGEClock(self.dtge_config.max_frame_delta)
        self.input = DTGEInput(self)
        self.audio = DTGEAudioManager(self.loader, self.assets)
        self.audio.set_master_volume(saved_settings["master_volume"])
        self.scenes = DTGESceneManager(self.render)
        self.optimizer = DTGEOptimizer(
            target_fps=saved_settings["target_fps"],
            adaptive=saved_settings["adaptive_quality"],
        )
        self.rt = DTGERayTracing(self)
        self.graphics = DTGEGraphicsSettings(
            show_fps=saved_settings["show_fps"],
            target_fps=saved_settings["target_fps"],
            adaptive_quality=saved_settings["adaptive_quality"],
            quality_level=saved_settings["quality_level"],
        )
        self.graphics.apply(self)

        self.elapsed_time = 0.0
        self.delta_time = 0.0
        self.fps = 0.0
        self._dtge_update_callbacks: list[Callable[[float], None]] = []
        self.taskMgr.add(self._dtge_tick, "dtge-runtime-tick")

    def add_update(self, callback: Callable[[float], None]) -> None:
        if callback not in self._dtge_update_callbacks:
            self._dtge_update_callbacks.append(callback)

    def remove_update(self, callback: Callable[[float], None]) -> None:
        if callback in self._dtge_update_callbacks:
            self._dtge_update_callbacks.remove(callback)

    def save_profile(self) -> bool:
        self.profile_data["settings"]["quality_level"] = self.optimizer.quality_level
        self.profile_data["settings"]["show_fps"] = self.graphics.show_fps
        self.profile_data["settings"]["target_fps"] = self.optimizer.target_fps
        self.profile_data["settings"]["adaptive_quality"] = self.optimizer.adaptive
        self.profile_data["settings"]["master_volume"] = self.audio.master_volume
        return self.profile_store.save(self.profile_data)

    def _dtge_tick(self, task):
        snapshot = self.clock.tick(globalClock.getDt())
        self.delta_time = snapshot.delta_time
        self.elapsed_time = snapshot.elapsed_time
        self.fps = snapshot.fps
        self.optimizer.update(self.delta_time)
        for callback in tuple(self._dtge_update_callbacks):
            callback(self.delta_time)
        return task.cont

    def destroy(self) -> None:
        self.save_profile()
        self.input.destroy()
        self.audio.destroy()
        self.scenes.clear()
        self.optimizer.reset()
        self.rt.disable()
        self._dtge_update_callbacks.clear()
        self.taskMgr.remove("dtge-runtime-tick")
        super().destroy()
