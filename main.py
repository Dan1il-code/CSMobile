"""CSMobile local launcher and Panorama-inspired web menu server.

Run with Python 3.13: python main.py
The menu is served locally; the Panda3D scene is started on demand.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from functools import partial
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
WEB_DIR = ROOT / "web"
_scene_process: subprocess.Popen[bytes] | None = None
_scene_lock = threading.Lock()


class CSMobileHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB_DIR), **kwargs)

    def translate_path(self, path: str) -> str:
        if urlparse(path).path == "/logo.png":
            return str(ROOT / "logo.png")
        return super().translate_path(path)

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/status":
            self._json(200, {"ok": True, "project": "CSMobile", "python": sys.version.split()[0], "dtge": "0.1.0"})
            return
        if path == "/":
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self) -> None:
        global _scene_process
        if urlparse(self.path).path != "/api/start":
            self._json(404, {"ok": False, "message": "Маршрут не найден"})
            return
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length > 4096:
            self._json(413, {"ok": False, "message": "Слишком большой запрос"})
            return
        if length:
            self.rfile.read(length)
        with _scene_lock:
            if _scene_process is not None and _scene_process.poll() is None:
                self._json(200, {"ok": True, "message": "Игровая сцена уже запущена"})
                return
            try:
                _scene_process = subprocess.Popen(
                    [sys.executable, "-m", "engine.scene"],
                    cwd=ROOT,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except OSError as exc:
                self._json(500, {"ok": False, "message": f"Не удалось запустить Panda3D: {exc}"})
                return
        self._json(200, {"ok": True, "message": "Panda3D: запуск сцены выполнен"})

    def _json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt: str, *args) -> None:
        print(f"[CSMobile] {args[0]}")


def main() -> None:
    parser = argparse.ArgumentParser(description="CSMobile launcher")
    parser.add_argument("--host", default="127.0.0.1", help="Bind address (default: localhost)")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true", help="Do not open a browser")
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), CSMobileHandler)
    url = f"http://127.0.0.1:{args.port}"
    print(f"CSMobile menu: {url}")
    print("Press Ctrl+C to stop.")
    if not args.no_browser:
        threading.Timer(0.7, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping CSMobile...")
    finally:
        server.server_close()
        with _scene_lock:
            if _scene_process is not None and _scene_process.poll() is None:
                _scene_process.terminate()


if __name__ == "__main__":
    main()
