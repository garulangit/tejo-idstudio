import base64
import io
import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import uuid
from pathlib import Path

from PIL import Image

from tools.simulate import chart

BRIDGE = Path(sys.executable).parent / "canon" / "bridge.exe"


def uuid4():
    return str(uuid.uuid4())


def simulator(root):
    stream = None
    seq = 0
    commands = queue.Queue()

    def read():
        for line in sys.stdin:
            commands.put(json.loads(line))
        commands.put(None)

    threading.Thread(target=read, daemon=True).start()

    def send(**data):
        print(json.dumps(dict(v=1, **data)), flush=True)

    while True:
        try:
            q = commands.get(timeout=0.25)
        except queue.Empty:
            if stream:
                seq += 1
                with Image.open(io.BytesIO(chart(seq))) as im:
                    im.thumbnail((300, 400))
                    buf = io.BytesIO()
                    im.save(buf, "JPEG")
                    send(
                        type="frame",
                        seq=seq,
                        streamId=stream,
                        jpegBase64=base64.b64encode(buf.getvalue()).decode(),
                    )
            continue
        if q is None:
            return
        op = q["op"]
        reply = dict(type="reply", requestId=q["requestId"])
        if op == "probe":
            send(**reply, ok=True, devices=[dict(id="0", model="SIMULATOR")])
            continue
        if op == "live.start":
            stream = q["requestId"]
        if op == "live.stop":
            stream = None
        if op == "capture":
            cap = q["captureId"]
            uuid.UUID(cap)
            f = root / (cap + ".jpg")
            send(**reply, ok=True)
            ids = dict(sessionId=q["sessionId"], captureId=cap)
            try:
                b = chart(uuid.uuid4().int % 999999)
                with f.with_suffix(".part").open("xb") as file:
                    file.write(b)
                    file.flush()
                    os.fsync(file.fileno())
                os.replace(f.with_suffix(".part"), f)
                send(type="downloaded", fileToken=f.name, bytes=len(b), **ids)
            except OSError:
                send(type="failed", error="WRITE_FAILED", **ids)
            continue
        send(**reply, ok=True)
        if op == "close":
            return


class Camera:
    def __init__(self, sim):
        if not sim and not BRIDGE.is_file():
            raise ValueError("Bridge Canon tidak tersedia. Gunakan Manual.")
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        args = (
            [sys.executable]
            + ([] if getattr(sys, "frozen", False) else [str(Path(__file__).parent / "studio.py")])
            + ["--sim"]
            if sim
            else [str(BRIDGE)]
        )
        self.proc = subprocess.Popen(
            args + [str(self.root)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            cwd=Path(args[0]).parent,
        )
        self.events = queue.Queue(16)
        self.frame = ""
        self.stream = None
        self.seq = 0
        threading.Thread(target=self.reader, daemon=True).start()
        try:
            self.model = self.request("probe")["devices"][0]["model"]
            self.request("connect", deviceId="0")
            self.request("live.start")
        except Exception:
            self.close()
            raise

    def reader(self):
        try:
            while True:
                line = self.proc.stdout.readline(4000001)
                if not line or len(line) > 4000000:
                    break
                obj = json.loads(line)
                if obj["v"] != 1:
                    break
                if obj["type"] == "frame":
                    if self.stream and obj["streamId"] == self.stream and obj["seq"] > self.seq:
                        base64.b64decode(obj["jpegBase64"], validate=True)
                        self.frame = obj["jpegBase64"]
                        self.seq = obj["seq"]
                elif obj["type"] == "state":
                    if obj.get("state") in ("fault", "disconnected"):
                        break
                else:
                    self.events.put_nowait(obj)
        except Exception:
            pass
        finally:
            self.stream = None
            if not self.events.full():
                self.events.put_nowait(None)

    def next(self):
        try:
            e = self.events.get(timeout=16)
        except queue.Empty:
            raise ValueError("TIMEOUT • sambungkan kembali") from None
        if not e:
            raise ValueError("Kamera terputus")
        return e

    def request(self, op, **kw):
        rid = uuid4()
        if op == "live.start":
            self.stream = rid
        self.proc.stdin.write(
            (json.dumps(dict(v=1, op=op, requestId=rid, timeoutMs=15000, **kw)) + "\n").encode()
        )
        self.proc.stdin.flush()
        e = self.next()
        if e.get("type") != "reply" or e.get("requestId") != rid or not e.get("ok"):
            raise ValueError(e.get("error", "Balasan kamera tidak cocok"))
        return e

    def capture(self, session):
        cap = uuid4()
        self.request("capture", sessionId=session, captureId=cap)
        e = self.next()
        if (
            e.get("type") != "downloaded"
            or e.get("captureId") != cap
            or e.get("sessionId") != session
            or e.get("fileToken") != cap + ".jpg"
        ):
            raise ValueError(e.get("error", "Transfer tidak cocok"))
        p = self.root / (cap + ".jpg")
        if p.is_symlink() or not 0 < p.stat().st_size == e["bytes"] <= 64000000:
            raise ValueError("Ukuran JPEG tidak sesuai")
        with Image.open(p, formats=["JPEG"]) as im:
            im.load()
        return p.read_bytes()

    def close(self):
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=2)
        except (OSError, subprocess.TimeoutExpired):
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()
        self.tmp.cleanup()
