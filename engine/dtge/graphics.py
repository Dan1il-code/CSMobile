"""Graphics configuration helpers for DTGE."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class DTGEGraphicsSettings:
    """Centralized camera and diagnostics settings.

    The defaults are designed for a balanced desktop/mobile 3D prototype.
    Actual renderer quality still depends on the selected Panda3D backend
    and the device's GPU capabilities.
    """

    fov: float = 82.0
    near_clip: float = 0.08
    far_clip: float = 180.0
    show_fps: bool = False

    def apply(self, app) -> None:
        app.setFrameRateMeter(bool(self.show_fps))

    def apply_camera(self, lens) -> None:
        lens.setFov(float(self.fov))
        lens.setNearFar(float(self.near_clip), float(self.far_clip))

    @classmethod
    def performance(cls) -> "DTGEGraphicsSettings":
        return cls(fov=78.0, near_clip=0.10, far_clip=120.0)

    @classmethod
    def balanced(cls) -> "DTGEGraphicsSettings":
        return cls(fov=82.0, near_clip=0.08, far_clip=180.0)

    @classmethod
    def quality(cls) -> "DTGEGraphicsSettings":
        return cls(fov=86.0, near_clip=0.06, far_clip=260.0)
