"""CSMobile desktop and Android application entry point.

Run on a desktop with Python 3.13:
    py -3.13 main.py

This starts the native Panda3D application directly. It does not start
an HTTP server and does not open a web browser.
"""
from __future__ import annotations

import sys


def main() -> int:
    if sys.version_info[:2] != (3, 13):
        print(
            "CSMobile requires Python 3.13. "
            f"Current version: {sys.version.split()[0]}",
            file=sys.stderr,
        )
        return 2

    try:
        from engine.scene import CSMobileScene
    except ModuleNotFoundError as exc:
        if exc.name in {"panda3d", "direct"}:
            print(
                "Panda3D is not installed in this Python environment.\n"
                "Install dependencies with:\n"
                "  py -3.13 -m pip install --pre -r requirements.txt",
                file=sys.stderr,
            )
            return 2
        raise

    print("Starting CSMobile native application...")
    try:
        CSMobileScene().run()
    except KeyboardInterrupt:
        print("\nCSMobile stopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
