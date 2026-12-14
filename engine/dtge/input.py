"""Keyboard and action input abstraction for DTGE."""
from __future__ import annotations

from collections.abc import Callable


class DTGEInput:
    """Tracks held keys and binds one-shot actions without game-specific code."""

    def __init__(self, base) -> None:
        self.base = base
        self._held: dict[str, bool] = {}
        self._hold_keys: set[str] = set()
        self._action_keys: set[str] = set()

    def bind_hold(self, key: str, action: str) -> None:
        key = str(key)
        action = str(action)
        self._hold_keys.add(key)
        self.base.accept(key, self._set_held, [action, True])
        self.base.accept(key + "-up", self._set_held, [action, False])

    def bind_action(self, key: str, callback: Callable[[], None]) -> None:
        key = str(key)
        self._action_keys.add(key)
        self.base.accept(key, callback)

    def _set_held(self, action: str, pressed: bool) -> None:
        self._held[action] = bool(pressed)

    def is_held(self, action: str) -> bool:
        return bool(self._held.get(str(action), False))

    def clear(self) -> None:
        for action in tuple(self._held):
            self._held[action] = False

    def destroy(self) -> None:
        self.clear()
        for key in self._hold_keys:
            self.base.ignore(key)
            self.base.ignore(key + "-up")
        for key in self._action_keys:
            self.base.ignore(key)
        self._hold_keys.clear()
        self._action_keys.clear()
