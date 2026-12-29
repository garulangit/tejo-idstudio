"""Shell offline TJ ID Studio."""

import sys, os, argparse, threading, secrets, socket, asyncio, webbrowser, time
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core import Lock, BASE, safe, probe, require, uid
from app.service import Studio
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
import uvicorn


class Hub:
    studio = None

    def __init__(self, base):
        self.base = Path(base).absolute()
        require(
            self.base.parent != self.base
            and not self.base.resolve().is_relative_to(BASE),
            "Pilih folder data khusus di luar aplikasi.",
        )
        probe(self.base)
        self.lock = Lock(self.base / ".lock")
        self.mutex = threading.RLock()

    def close(self):
        if self.studio:
            self.studio.close()
        self.lock.close()

    def dispatch(self, action, body):
        data = body.get("data", {})
        with self.mutex:
            if action == "health":
                return dict(
                    base=str(self.base),
                    projects=[
                        p.name
                        for p in self.base.iterdir()
                        if (p / "DB/studio.db").is_file()
                    ],
                    opened=self.studio is not None,
                )
            if action == "open":
                name = ("Uji - " if data["demo"] else "Kru - ") + safe(data["name"])
                if not self.studio:
                    self.studio = Studio(
                        self.base / name, bool(data["demo"]), live=True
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
                and not secrets.compare_digest(
                    h.get("x-studio", "").encode(), token.encode()
                )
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
        except Exception:
            return JSONResponse(
                "Operasi gagal. Periksa izin folder, berkas dan ruang disk.", 500
            )

    @app.get("/api/events")
    async def events(req: Request):
        async def stream():
            last = None
            while not await req.is_disconnected():
                if hub.studio:
                    seq = await asyncio.to_thread(hub.studio.sequence)
                    if last != seq:
                        yield f"id: {seq}\ndata: {seq}\n\n"
                        last = seq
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

    app.mount(
        "/", StaticFiles(directory=BASE / "frontend/dist", html=True, check_dir=False)
    )
    return app


def launch():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path.home() / "TJ-ID-Studio")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args()
    hub = Hub(args.data)
    sock = socket.socket()
    sock.bind(("127.0.0.1", args.port))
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
            print(url, flush=True)
            server.run(sockets=[sock])
        else:
            thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]})
            thread.start()
            try:
                while thread.is_alive() and not server.started:
                    time.sleep(0.05)
                if sys.platform == "win32":
                    import webview

                    webview.create_window(
                        "TJ ID Studio", url, width=1280, height=760, min_size=(920, 580)
                    )
                    webview.start(gui="edgechromium", private_mode=True)
                else:
                    webbrowser.open(url)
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
    launch()
