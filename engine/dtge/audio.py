"""Audio resource manager for DTGE."""
from __future__ import annotations

from pathlib import Path
from typing import Any


class DTGEAudioManager:
    """Loads and controls sound resources while keeping asset paths safe."""

    def __init__(self, loader, assets) -> None:
        self.loader = loader
        self.assets = assets
        self._sounds: set[Any] = set()

    def load_sound(self, relative_path: str | Path):
        path = self.assets.path(relative_path)
        if not path.is_file():
            return None
        try:
            sound = self.loader.loadSfx(str(path))
        except Exception:
            return None
        if sound is not None:
            self._sounds.add(sound)
        return sound

    def play(self, sound, volume: float = 1.0, loop: bool = False) -> bool:
        if sound is None:
            return False
        try:
            sound.setVolume(max(0.0, min(1.0, float(volume))))
            sound.setLoop(bool(loop))
            sound.play()
            return True
        except Exception:
            return False

    def stop(self, sound) -> None:
        if sound is not None:
            try:
                sound.stop()
            except Exception:
                pass

    def stop_all(self) -> None:
        for sound in tuple(self._sounds):
            self.stop(sound)

    def unload(self, sound) -> None:
        self.stop(sound)
        self._sounds.discard(sound)

    def destroy(self) -> None:
        self.stop_all()
        self._sounds.clear()
