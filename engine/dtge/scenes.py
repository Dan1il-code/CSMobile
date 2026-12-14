"""Scene root lifecycle manager for DTGE."""
from __future__ import annotations


class DTGESceneManager:
    """Creates, activates and removes named scene roots."""

    def __init__(self, parent) -> None:
        self.parent = parent
        self._roots: dict[str, object] = {}
        self.active_name: str | None = None

    def create(self, name: str):
        key = str(name)
        if not key:
            raise ValueError("Scene name cannot be empty")
        if key in self._roots:
            self.remove(key)
        root = self.parent.attachNewNode("scene-" + key)
        root.hide()
        self._roots[key] = root
        return root

    def register(self, name: str, root) -> None:
        key = str(name)
        if not key:
            raise ValueError("Scene name cannot be empty")
        if key in self._roots and self._roots[key] != root:
            self.remove(key)
        self._roots[key] = root
        root.hide()

    def get(self, name: str):
        return self._roots.get(str(name))

    def set_active(self, name: str) -> bool:
        key = str(name)
        if key not in self._roots:
            return False
        for scene_name, root in tuple(self._roots.items()):
            if scene_name == key:
                root.show()
            else:
                root.hide()
        self.active_name = key
        return True

    def remove(self, name: str) -> bool:
        key = str(name)
        root = self._roots.pop(key, None)
        if root is None:
            return False
        if self.active_name == key:
            self.active_name = None
        if not root.isEmpty():
            root.removeNode()
        return True

    def clear(self) -> None:
        for name in tuple(self._roots):
            self.remove(name)
