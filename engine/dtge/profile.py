"""Persistent local player profile and settings for CSMobile."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


DEFAULT_PROFILE = {
    "schema_version": 1,
    "player_name": "PLAYER",
    "best_score": 0,
    "total_score": 0,
    "completed_sessions": 0,
    "failed_sessions": 0,
    "settings": {
        "quality_level": 1,
        "show_fps": False,
        "target_fps": 60,
        "adaptive_quality": True,
        "master_volume": 0.8,
    },
}


def default_profile_path() -> Path:
    """Choose a writable per-user application data folder."""
    if os.name == "nt":
        root = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        return root / "CSMobile" / "profile.json"
    root = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return root / "csmobile" / "profile.json"


class DTGEProfileStore:
    """Small defensive JSON profile store with atomic writes."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path is not None else default_profile_path()

    @staticmethod
    def _merge(data: dict[str, Any]) -> dict[str, Any]:
        result = json.loads(json.dumps(DEFAULT_PROFILE))
        for key in ("player_name", "best_score", "total_score",
                    "completed_sessions", "failed_sessions"):
            if key in data:
                result[key] = data[key]
        if isinstance(data.get("settings"), dict):
            result["settings"].update(data["settings"])
        result["schema_version"] = DEFAULT_PROFILE["schema_version"]
        result["player_name"] = str(result["player_name"])[:20] or "PLAYER"
        for key in ("best_score", "total_score", "completed_sessions", "failed_sessions"):
            result[key] = max(0, int(result[key]))
        settings = result["settings"]
        settings["quality_level"] = max(0, min(2, int(settings["quality_level"])))
        settings["target_fps"] = max(30, min(120, int(settings["target_fps"])))
        settings["master_volume"] = max(0.0, min(1.0, float(settings["master_volume"])))
        settings["show_fps"] = bool(settings["show_fps"])
        settings["adaptive_quality"] = bool(settings["adaptive_quality"])
        return result

    def load(self) -> dict[str, Any]:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raise ValueError("Profile root must be an object")
            return self._merge(raw)
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            return self._merge({})

    def save(self, data: dict[str, Any]) -> bool:
        try:
            cleaned = self._merge(data)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix(self.path.suffix + ".tmp")
            temporary.write_text(
                json.dumps(cleaned, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            temporary.replace(self.path)
            return True
        except (OSError, ValueError, TypeError):
            return False

    def record_session(self, data: dict[str, Any], score: int, completed: bool) -> dict[str, Any]:
        updated = self._merge(data)
        score = max(0, int(score))
        updated["total_score"] += score
        updated["best_score"] = max(updated["best_score"], score)
        key = "completed_sessions" if completed else "failed_sessions"
        updated[key] += 1
        self.save(updated)
        return updated
