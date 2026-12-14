"""Capability gate for a future DTGE hardware ray-tracing renderer."""
from __future__ import annotations
from dataclasses import dataclass

@dataclass(frozen=True)
class RayTracingStatus:
    available: bool
    enabled: bool
    backend: str
    vendor: str
    reason: str

class DTGERayTracing:
    """Does not infer RT support from GPU branding; requires renderer integration."""
    def __init__(self, app=None):
        self.app=app; self._enabled=False; self._available=False
        self._backend="unknown"; self._vendor="unknown"
        self._reason=("No verified DXR/Vulkan-RT integration is connected. "
                      "The standard Panda3D OpenGL/GLES path does not expose a portable RT pipeline.")
        gsg=getattr(getattr(app,"win",None),"getGsg",lambda:None)()
        if gsg is None:
            self._backend="unavailable"; self._reason="No active graphics context is available."
        else:
            try: self._backend=str(gsg.getDriverRenderer())
            except Exception: self._backend=type(gsg).__name__
            try: self._vendor=str(gsg.getDriverVendor())
            except Exception: self._vendor="unknown"
    @property
    def status(self):
        return RayTracingStatus(self._available,self._enabled,self._backend,self._vendor,self._reason)
    def is_supported(self): return self._available
    def enable(self,value=True):
        if not value: self._enabled=False; return True
        if not self._available: self._enabled=False; return False
        self._enabled=True; return True
    def disable(self): self._enabled=False

def create(app=None):
    return DTGERayTracing(app)
