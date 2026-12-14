"""Simple axis-aligned collision world for DTGE prototypes."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CollisionBox:
    center_x: float
    center_y: float
    half_width: float
    half_depth: float
    padding: float = 0.0

    def contains(self, x: float, y: float) -> bool:
        return (
            abs(x - self.center_x) <= self.half_width + self.padding
            and abs(y - self.center_y) <= self.half_depth + self.padding
        )


class CollisionWorld:
    """Provides bounded movement and basic rectangle obstacle checks."""

    def __init__(self, half_extent: float = 12.0, player_radius: float = 0.28) -> None:
        self.half_extent = max(1.0, float(half_extent))
        self.player_radius = max(0.0, float(player_radius))
        self.obstacles: list[CollisionBox] = []

    def add_box(self, center_x: float, center_y: float, half_width: float, half_depth: float, padding: float = 0.0) -> None:
        self.obstacles.append(CollisionBox(
            float(center_x), float(center_y),
            max(0.0, float(half_width)),
            max(0.0, float(half_depth)),
            max(0.0, float(padding)),
        ))

    def is_blocked(self, position) -> bool:
        x = float(position.x)
        y = float(position.y)
        limit = self.half_extent - self.player_radius
        if abs(x) > limit or abs(y) > limit:
            return True
        return any(box.contains(x, y) for box in self.obstacles)

    def clamp(self, position):
        limit = self.half_extent - self.player_radius
        position.x = max(-limit, min(limit, float(position.x)))
        position.y = max(-limit, min(limit, float(position.y)))
        return position
