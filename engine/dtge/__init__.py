"""DTGE — Dan1il Team Game Engine 0.3.0."""
from .application import DTGEApplication, DTGEConfig
from .assets import AssetManager
from .audio import DTGEAudioManager
from .camera import FirstPersonCamera
from .clock import ClockSnapshot, DTGEClock, FixedStepClock
from .entities import EntityRecord, EntityRegistry
from .graphics import DTGEGraphicsSettings
from .input import DTGEInput
from .scenes import DTGESceneManager
from .world import CollisionBox, CollisionWorld

__version__ = "0.3.0"

__all__ = [
    "DTGEApplication",
    "DTGEConfig",
    "AssetManager",
    "DTGEAudioManager",
    "FirstPersonCamera",
    "ClockSnapshot",
    "DTGEClock",
    "FixedStepClock",
    "EntityRecord",
    "EntityRegistry",
    "DTGEGraphicsSettings",
    "DTGEInput",
    "DTGESceneManager",
    "CollisionBox",
    "CollisionWorld",
]
