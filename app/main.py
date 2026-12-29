"""Shell offline TJ ID Studio."""

import argparse
import asyncio
import json
import os
import secrets
import socket
import sqlite3
import sys
import tempfile
import threading
import time
import webbrowser
from contextlib import ExitStack
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from app.core import BASE, Lock, atomic, day, local_root, probe, require, safe, uid
from app.service import Studio
from app.smoke import smoke


class Hub:
    studio = None
    shutdown = None
    pointer = None
    problem = ""

    def __init__(self, base, backup=None, picker=None):
        self.backup = backup
        self.picker = picker
        self.base = local_root(base)
        require(
            self.base.parent != self.base and not self.base.resolve().is_relative_to(BASE),
            "Pilih folder data khusus di luar aplikasi.",
        )
        probe(self.base)
        self.lock = Lock(self.base / ".lock")
        self.mutex = threading.RLock()

    def remember(self, path):
        self.pointer = path
        if not path.is_file():
            return
        try:
            last = json.loads(path.read_text(encoding="utf8"))
            base = local_root(last["base"])
            backup = local_root(last["backup"]) if last["backup"] else None
            name = ("Uji - " if last["demo"] else "Kru - ") + safe(last["name"])
            db = base / name / "DB/studio.db"
            require(
                db.is_file()
                and db.stat().st_size
                and db.resolve() == db
                and (not backup or backup.is_dir())
            )
            require(not base.is_relative_to(BASE) and base.parent != base)
            if base != self.base:
                lock = Lock(base / ".lock")
                self.lock.close()
                self.lock = lock
                self.base = base
            self.backup = backup
            self.dispatch("open", {"data": last})
        except (ValueError, TypeError, KeyError, OSError, sqlite3.Error):
            self.problem = "Kegiatan terakhir tidak dapat dibuka. Sambungkan drive, pilih kembali folder atau pulihkan cadangan ke kegiatan baru."

    def close(self):
        if self.studio:
            self.studio.close()
        self.lock.close()

    def dispatch(self, action, body):
        data = body.get("data", {})
        with self.mutex:
            if action == "shutdown" and self.shutdown:
                self.shutdown()
                return True
            if action == "forget":
                require(self.pointer)
                self.pointer.unlink(missing_ok=True)
                return True
            if action == "pick":
                require(self.picker and not self.studio, "Pilih lokasi sebelum membuka kegiatan.")
                folder = self.picker()
                if folder:
                    path = Path(folder).resolve()
                    require(
                        path.parent != path
                        and not path.is_relative_to(BASE)
                        and not path.as_posix().startswith("//"),
                        "Pilih folder lokal khusus.",
                    )
                    probe(path)
                    if data.get("backup"):
                        require(
                            not path.is_relative_to(self.base), "Pilih tujuan di luar folder kerja."
                        )
                        self.backup = path
                    elif path != self.base:
                        require(
                            not self.backup or not self.backup.is_relative_to(path),
                            "Pisahkan folder kerja dan tujuan cadangan.",
                        )
                        lock = Lock(path / ".lock")
                        self.lock.close()
                        self.lock = lock
                        self.base = path
                action = "health"
            if action == "health":
                return {
                    "problem": self.problem,
                    "base": str(self.base),
                    "canPick": self.picker is not None,
                    "backup": str(self.backup or "Backups dalam kegiatan"),
                    "projects": [
                        p.name
                        for p in self.base.iterdir()
                        if p.name.startswith(("Kru - ", "Uji - "))
                        and (p / "DB/studio.db").is_file()
                    ],
                    "opened": self.studio is not None,
                }
            if action == "open":
                name = ("Uji - " if data["demo"] else "Kru - ") + safe(data["name"])
                if not self.studio:
                    path = self.base / name
                    if path.exists():
                        db = path / "DB/studio.db"
                        require(
                            db.is_file() and db.stat().st_size and db.resolve() == db,
                            "Database tidak tersedia. Pulihkan cadangan.",
                        )
                    elif self.problem:
                        require(data.get("create"), "Konfirmasi pembuatan kegiatan baru.")
                    self.studio = Studio(
                        self.base / name, bool(data["demo"]), live=True, destination=self.backup
                    )
                if self.pointer and self.studio.root.name == name:
                    atomic(
                        self.pointer,
                        json.dumps(
                            {
                                "base": str(self.base),
                                "backup": str(self.backup or ""),
                                "name": data["name"],
                                "demo": bool(data["demo"]),
                            }
                        ).encode(),
                    )
                require(
                    self.studio.root.name == name,
                    "Tutup aplikasi untuk berganti kegiatan.",
                )
            studio = self.studio
        require(studio, "Pilih kegiatan dulu.")
        return studio.call(
            "state" if action == "open" else action,
            data if action != "open" else {},
            body.get("key") or uid(),
        )


def api(hub, port, token):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    host = f"127.0.0.1:{port}"

    @app.middleware("http")
    async def protect(req: Request, next_call):
        h = req.headers
        if (
            h.get("host") != host
            or h.get("origin", "http://" + host) != "http://" + host
            or (
                req.url.path.startswith("/api")
                and not secrets.compare_digest(h.get("x-studio", "").encode(), token.encode())
            )
        ):
            return JSONResponse("Akses ditolak.", 403)
        res = await next_call(req)
        res.headers.update(
            {
                "Cache-Control": "no-store",
                "Referrer-Policy": "no-referrer",
                "Content-Security-Policy": "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
            }
        )
        return res

    @app.post("/api/{action}")
    def execute(action: str, body: dict):
        try:
            return hub.dispatch(action, body)
        except ValueError as err:
            return JSONResponse(str(err), 409)
        except (KeyError, TypeError, AttributeError):
            return JSONResponse("Periksa data masukan.", 422)
        except (sqlite3.Error, OSError, RuntimeError):
            return JSONResponse("Operasi gagal. Periksa izin folder, berkas dan ruang disk.", 500)

    @app.get("/api/events")
    async def events(req: Request):
        async def stream():
            last = None
            while not await req.is_disconnected():
                if hub.studio:
                    seq = await asyncio.to_thread(hub.studio.sequence)
                    if last != (seq, day()):
                        yield f"id: {seq}\ndata: {seq}\n\n"
                        last = (seq, day())
                await asyncio.sleep(0.6)

        return StreamingResponse(stream(), media_type="text/event-stream")

    @app.get("/fonts/{weight}")
    def font(weight: int):
        require(weight in (400, 700))
        return FileResponse(
            BASE
            / "renderer/Templates/Fonts/Poppins"
            / ("Poppins_400Regular.ttf" if weight == 400 else "Poppins_700Bold.ttf")
        )

    app.mount("/", StaticFiles(directory=BASE / "frontend/dist", html=True, check_dir=False))
    return app


def message(text):
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.user32.MessageBoxW(None, text, "TJ ID Studio", 0)
    else:
        print(text)


def webview_available():
    if sys.platform != "win32":
        return False
    import winreg

    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        for key in (
            r"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients",
            r"SOFTWARE\Microsoft\EdgeUpdate\Clients",
        ):
            try:
                with winreg.OpenKey(hive, key) as clients:
                    for i in range(winreg.QueryInfoKey(clients)[0]):
                        try:
                            with winreg.OpenKey(clients, winreg.EnumKey(clients, i)) as component:
                                if (
                                    "webview2" in winreg.QueryValueEx(component, "name")[0].lower()
                                    and winreg.QueryValueEx(component, "pv")[0] != "0.0.0.0"
                                ):
                                    return True
                        except OSError:
                            continue
            except OSError:
                continue
    return False


def launch(stack):
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path.home() / "TJ-ID-Studio")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--backup", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--diagnostics", action="store_true")
    args = parser.parse_args()
    testing = args.self_test or args.diagnostics
    if testing:
        args.data = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="tj-smoke-")))
        args.backup = None
        args.port = 0
        args.headless = False
    elif sys.platform == "win32" and not args.headless:
        lock_dir = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "TJ-ID-Studio"
        lock_dir.mkdir(exist_ok=True)
        try:
            lock = Lock(lock_dir / ".app.lock")
        except ValueError:
            import ctypes
            from ctypes import wintypes

            user = ctypes.WinDLL("user32")
            user.FindWindowW.restype = wintypes.HWND
            for _ in range(50):
                handle = user.FindWindowW(None, "TJ ID Studio")
                if handle:
                    user.ShowWindow(wintypes.HWND(handle), 9)
                    user.SetForegroundWindow(wintypes.HWND(handle))
                    return
                time.sleep(0.1)
            raise
        stack.callback(lock.close)
    hub = Hub(args.data, args.backup)
    if not testing:
        hub.remember(
            (lock_dir if sys.platform == "win32" and not args.headless else hub.base)
            / ".last-desktop.json"
        )
    sock = socket.socket()
    sock.bind(("127.0.0.1", args.port))
    sock.listen(64)  # Accept queued browser connections before publishing the local port.
    port = sock.getsockname()[1]
    token = secrets.token_urlsafe()
    url = f"http://127.0.0.1:{port}/#{token}"
    server = uvicorn.Server(
        uvicorn.Config(
            api(hub, port, token),
            log_config=None,
            access_log=False,
            timeout_graceful_shutdown=2,
            ws="none",
        )
    )
    try:
        if args.headless:
            hub.shutdown = lambda: setattr(server, "should_exit", True)
            print(url, flush=True)
            server.run(sockets=[sock])
        else:
            thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]})
            thread.start()
            try:
                while thread.is_alive() and not server.started:
                    time.sleep(0.05)
                require(server.started, "Server lokal tidak dapat dimulai.")
                if testing:
                    smoke(port, token)
                    if args.diagnostics:
                        from app.design import IMPACT

                        message(
                            "Desktop 1.1 · Uji API, render, backup dan restore berhasil.\nImpact "
                            + ("terdeteksi" if IMPACT.is_file() else "tidak ditemukan")
                            + "\nWebView2 "
                            + ("terdeteksi" if webview_available() else "tidak terdeteksi")
                        )
                elif webview_available():
                    import webview

                    window = webview.create_window(
                        "TJ ID Studio", url, width=1280, height=760, min_size=(920, 580)
                    )

                    def choose():
                        selected = window.create_file_dialog(webview.FileDialog.FOLDER)
                        return selected[0] if selected else None

                    hub.picker = choose
                    webview.start(gui="edgechromium", private_mode=True)
                else:
                    require(webbrowser.open(url), "Tidak dapat membuka browser lokal.")
                    if sys.platform == "win32":
                        message(
                            "WebView2 tidak terdeteksi. Studio dibuka di browser lokal. Pasang Microsoft Edge WebView2 Runtime dari Microsoft untuk memakai jendela desktop. Klik OK untuk menghentikan aplikasi setelah selesai."
                        )
                    else:
                        thread.join()
            finally:
                server.should_exit = True
                thread.join()
    finally:
        hub.close()
        sock.close()


if __name__ == "__main__":
    import multiprocessing

    multiprocessing.freeze_support()
    try:
        with ExitStack() as stack:
            launch(stack)
    except (OSError, ValueError, RuntimeError, ImportError, sqlite3.Error) as err:
        if "--self-test" in sys.argv or "--headless" in sys.argv:
            raise
        message(
            str(err)
            if isinstance(err, ValueError)
            else "Gagal membuka studio. Periksa folder data, izin dan instalasi. Jalankan diagnostik."
        )
        sys.exit(1)
