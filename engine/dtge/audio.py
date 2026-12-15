"""Audio resource manager for DTGE."""
from __future__ import annotations

from pathlib import Path
from typing import Any


class DTGEAudioManager:
    """Loads and controls sound resources while keeping asset paths safe."""

    def __init__(self, loader, assets) -> None:
        self.loader = loader
        self.assets = assets
        self._sounds: list[Any] = []
        self.master_volume = 0.8

    def load_sound(self, relative_path: str | Path):
        path = self.assets.path(relative_path)
        if not path.is_file():
            return None
        try:
            sound = self.loader.loadSfx(self.assets.panda_path(relative_path))
        except Exception:
            return None
        if sound is not None:
            if sound not in self._sounds:
                self._sounds.append(sound)
        return sound

    def set_master_volume(self, value: float) -> None:
        self.master_volume = max(0.0, min(1.0, float(value)))

    def play(self, sound, volume: float = 1.0, loop: bool = False) -> bool:
        if sound is None:
            return False
        try:
            sound.setVolume(max(0.0, min(1.0, float(volume))) * self.master_volume)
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
        if sound in self._sounds:
            self._sounds.remove(sound)

    def destroy(self) -> None:
        self.stop_all()
        self._sounds.clear()
