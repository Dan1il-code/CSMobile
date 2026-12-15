"""DTGE — Dan1il Team Game Engine."""
from .application import DTGEApplication, DTGEConfig
from .assets import AssetManager
from .audio import DTGEAudioManager
from .camera import FirstPersonCamera
from .clock import ClockSnapshot, DTGEClock, FixedStepClock
from .entities import EntityRecord, EntityRegistry
from .graphics import DTGEGraphicsSettings
from .input import DTGEInput
from .optimization import DTGEOptimizer, PerformanceSnapshot
from .profile import DTGEProfileStore
from .rt import DTGERayTracing, RayTracingStatus
from .scenes import DTGESceneManager
from .world import CollisionBox, CollisionWorld

from . import rt

__version__ = "0.4.0"

__all__ = [
    "DTGEApplication", "DTGEConfig", "AssetManager", "DTGEAudioManager",
    "FirstPersonCamera", "ClockSnapshot", "DTGEClock", "FixedStepClock",
    "EntityRecord", "EntityRegistry", "DTGEGraphicsSettings", "DTGEInput",
    "DTGEOptimizer", "PerformanceSnapshot", "DTGEProfileStore",
    "DTGERayTracing", "RayTracingStatus", "DTGESceneManager",
    "CollisionBox", "CollisionWorld", "rt",
]
