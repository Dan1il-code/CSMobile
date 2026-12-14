"""DTGE — Dan1il Team Game Engine.

Runtime services and reusable gameplay systems built on top of Panda3D.
"""
from .application import DTGEApplication, DTGEConfig
from .assets import AssetManager
from .camera import FirstPersonCamera
from .clock import ClockSnapshot, DTGEClock, FixedStepClock
from .entities import EntityRecord, EntityRegistry
from .input import DTGEInput
from .world import CollisionBox, CollisionWorld

__all__ = [
    "DTGEApplication",
    "DTGEConfig",
    "AssetManager",
    "FirstPersonCamera",
    "ClockSnapshot",
    "DTGEClock",
    "FixedStepClock",
    "EntityRecord",
    "EntityRegistry",
    "DTGEInput",
    "CollisionBox",
    "CollisionWorld",
]
