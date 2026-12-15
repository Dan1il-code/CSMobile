"""Graphics configuration helpers for DTGE."""
from __future__ import annotations
from dataclasses import dataclass

@dataclass
class DTGEGraphicsSettings:
    fov: float = 82.0
    near_clip: float = 0.08
    far_clip: float = 180.0
    show_fps: bool = False
    target_fps: int = 60
    adaptive_quality: bool = True
    quality_level: int = 2
    ray_tracing: bool = False

    def apply(self, app) -> None:
        app.setFrameRateMeter(bool(self.show_fps))
        if hasattr(app,"optimizer"):
            app.optimizer.target_fps=max(15,int(self.target_fps))
            app.optimizer.adaptive=bool(self.adaptive_quality)
            app.optimizer.set_quality_level(self.quality_level)
        if hasattr(app,"rt") and self.ray_tracing:
            app.rt.enable(True)

    def apply_camera(self, lens):
        # Headless/no-window runs may not have a camera lens.
        if lens is None:
            return
        lens.setFov(float(self.fov))
        lens.setNearFar(float(self.near_clip), float(self.far_clip))
    @classmethod
    def performance(cls):
        return cls(fov=78.0,near_clip=0.10,far_clip=120.0,quality_level=0)
    @classmethod
    def balanced(cls):
        return cls(fov=82.0,near_clip=0.08,far_clip=180.0,quality_level=1)
    @classmethod
    def quality(cls):
        return cls(fov=86.0,near_clip=0.06,far_clip=260.0,quality_level=2)
