"""Safe project asset path management for DTGE."""
from __future__ import annotations

from pathlib import Path

from panda3d.core import Filename


class AssetManager:
    """Resolves project assets without allowing paths to escape the project root."""

    def __init__(self, project_root: str | Path) -> None:
        self.project_root = Path(project_root).resolve()

    def path(self, relative_path: str | Path) -> Path:
        candidate = (self.project_root / relative_path).resolve()
        try:
            candidate.relative_to(self.project_root)
        except ValueError as exc:
            raise ValueError("Asset path must stay inside the project directory") from exc
        return candidate

    def panda_path(self, relative_path: str | Path) -> Filename:
        """Return a Panda3D Filename converted from the host OS path."""
        return Filename.fromOsSpecific(str(self.path(relative_path)))

    def exists(self, relative_path: str | Path) -> bool:
        return self.path(relative_path).is_file()
