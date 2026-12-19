"""Import the CSMobile Blender Bridge exports into the game project.

Run from the repository root on the PC that has the Blender Bridge workspace:
    py -3.13 tools/import_blender_assets.py "C:/path/to/CSMobile Asset Pack/Exports"

The script copies the original GLB files and converts runtime models to BAM.
It never downloads files or opens a network listener.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ASSETS = {
    "CSMobile_Hero.glb": Path("models/characters/csmobile_hero.glb"),
    "CSMobile_Drone_Scout.glb": Path("models/drones/csmobile_drone_scout.glb"),
    "CSMobile_Drone_Striker.glb": Path("models/drones/csmobile_drone_striker.glb"),
    "CSMobile_Drone_Sentinel.glb": Path("models/drones/csmobile_drone_sentinel.glb"),
    "CSMobile_Arena_Props.glb": Path("models/arena/csmobile_arena_props.glb"),
}
RUNTIME_MODELS = {
    "CSMobile_Hero.glb": Path("models/characters/csmobile_hero.bam"),
    "CSMobile_Drone_Scout.glb": Path("models/drones/csmobile_drone_scout.bam"),
    "CSMobile_Drone_Striker.glb": Path("models/drones/csmobile_drone_striker.bam"),
    "CSMobile_Drone_Sentinel.glb": Path("models/drones/csmobile_drone_sentinel.bam"),
    "CSMobile_Arena_Props.glb": Path("models/arena/csmobile_arena_props.bam"),
}


def valid_glb(path: Path) -> bool:
    try:
        with path.open("rb") as stream:
            header = stream.read(12)
        return len(header) == 12 and header[:4] == b"glTF" and int.from_bytes(header[4:8], "little") == 2
    except OSError:
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Import Blender Bridge GLB exports into CSMobile.")
    parser.add_argument("export_dir", type=Path, help="Folder containing the five CSMobile_*.glb exports")
    parser.add_argument("--skip-bam", action="store_true", help="Copy GLB source files without BAM conversion")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[1]
    source_dir = args.export_dir.expanduser().resolve()
    if not source_dir.is_dir():
        parser.error(f"Export folder does not exist: {source_dir}")

    missing = [name for name in ASSETS if not (source_dir / name).is_file()]
    if missing:
        print("Missing Blender exports:", ", ".join(missing), file=sys.stderr)
        return 2

    converter = shutil.which("gltf2bam")
    if not args.skip_bam and not converter:
        print("gltf2bam was not found. Install the project's host requirements or use --skip-bam.", file=sys.stderr)
        return 3

    for filename, relative_destination in ASSETS.items():
        source = source_dir / filename
        if not valid_glb(source):
            print(f"Invalid GLB v2 file: {source}", file=sys.stderr)
            return 4
        destination = repo_root / relative_destination
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        print(f"Copied {filename} -> {relative_destination.as_posix()}")

        if not args.skip_bam:
            bam_destination = repo_root / RUNTIME_MODELS[filename]
            bam_destination.parent.mkdir(parents=True, exist_ok=True)
            result = subprocess.run(
                [converter, str(destination), str(bam_destination)],
                cwd=repo_root,
                check=False,
                capture_output=True,
                text=True,
            )
            if result.returncode != 0 or not bam_destination.is_file() or bam_destination.stat().st_size == 0:
                print(f"BAM conversion failed for {filename}.", file=sys.stderr)
                if result.stdout:
                    print(result.stdout, file=sys.stderr)
                if result.stderr:
                    print(result.stderr, file=sys.stderr)
                return result.returncode or 5
            print(f"Converted -> {bam_destination.relative_to(repo_root).as_posix()}")

    print("CSMobile Blender assets imported successfully.")
    if args.skip_bam:
        print("Only source GLB files were copied; the game will keep its procedural fallback until BAM files are generated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
