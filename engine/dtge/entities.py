"""Lightweight entity registry for DTGE prototype scenes."""
from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Callable
from typing import Any


@dataclass
class EntityRecord:
    name: str
    node: Any
    update: Callable[[float], None] | None = None
    active: bool = True


class EntityRegistry:
    """Owns scene nodes and optional update callbacks by stable entity name."""

    def __init__(self) -> None:
        self._entities: dict[str, EntityRecord] = {}

    def add(self, name: str, node, update: Callable[[float], None] | None = None) -> EntityRecord:
        key = str(name)
        if not key:
            raise ValueError("Entity name cannot be empty")
        if key in self._entities:
            raise ValueError("Entity already exists: " + key)
        record = EntityRecord(key, node, update)
        self._entities[key] = record
        return record

    def get(self, name: str) -> EntityRecord | None:
        return self._entities.get(str(name))

    def remove(self, name: str, remove_node: bool = True) -> bool:
        record = self._entities.pop(str(name), None)
        if record is None:
            return False
        if remove_node and record.node is not None:
            record.node.removeNode()
        return True

    def update(self, delta_time: float) -> None:
        for record in tuple(self._entities.values()):
            if record.active and record.update is not None:
                record.update(float(delta_time))

    def clear(self, remove_nodes: bool = True) -> None:
        for name in tuple(self._entities):
            self.remove(name, remove_node=remove_nodes)

    def __len__(self) -> int:
        return len(self._entities)
