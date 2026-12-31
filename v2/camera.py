import base64
import io
import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path

from PIL import Image, ImageDraw

from sdk_package import VERSION, runtime_status
from tools.simulate import chart

BRIDGE = Path(sys.executable).parent / "canon" / "bridge.exe"


ERRORS = {
    "SDK_HASH": "Integritas runtime gagal. Impor ulang paket resmi di Pengaturan.",
    "SDK_MISSING": "Runtime Canon tidak ditemukan. Pilih USB Windows atau pasang EDSDK x64 resmi.",
    "SDK_ARCH": "EDSDK bukan x64. Gunakan folder EDSDK_64/Dll.",
    "SDK_INCOMPATIBLE": "Versi EDSDK tidak cocok. Impor ulang paket resmi x64 di Pengaturan.",
    "SDK_DEPENDENCY": "Gagal memuat runtime. Periksa EDSDK.dll dan EdsImage.dll x64 dari paket yang sama.",
    "SDK_ERROR": "Perintah EDSDK gagal. Pastikan kamera dalam mode foto dan siap.",
    "NO_DEVICE": "Kamera belum terdeteksi. Periksa kabel data, mode USB Impor foto/kendali jarak jauh dan daya kamera.",
    "MULTIPLE": "Hubungkan satu kamera saja.",
    "DISCONNECTED": "Koneksi terputus. Sambungkan ulang kabel USB dan coba lagi.",
    "BUSY": "Kamera sibuk. Tutup EOS Utility, aplikasi kamera lain dan menu kamera, lalu coba lagi.",
    "CAPTURE_FAILED": "Kamera gagal memotret. Periksa fokus, kartu memori dan setelan pemotretan.",
    "AF_FAILED": "Autofokus gagal. Periksa cahaya dan fokus lensa.",
    "CARD": "Periksa kartu memori kamera.",
    "PHOTO_MODE": "Gunakan mode foto, bukan video.",
    "RAW_ONLY": "Tidak menerima JPEG. Pilih kualitas JPEG Large di kamera.",
    "STALE_SESSION": "Transfer tidak terikat ke sesi ini. Tunggu kamera selesai, lalu sambungkan ulang.",
    "EVF_TIMEOUT": "Live View belum mengirim gambar. Periksa mode foto, tutup menu kamera dan sambungkan ulang.",
    "TIMEOUT": "Batas waktu transfer terlewati. Periksa kamera sebelum menjepret lagi.",
    "INVALID_JPEG": "JPEG dari kamera tidak valid.",
    "WRITE_FAILED": "Tidak bisa menyimpan JPEG. Periksa ruang disk dan izin folder.",
    "USB_COMMAND": "Kamera menolak perintah USB. Gunakan mode foto tunggal dan kualitas JPEG.",
    "USB_PROPERTIES": "Pengaturan transfer USB tidak terbaca. Periksa mode koneksi atau gunakan EDSDK resmi.",
    "PTP_DATA": "Paket USB tidak lengkap. Hubungkan kamera langsung ke laptop.",
    "WPD": "Driver Windows tidak dapat meneruskan perintah kamera. Periksa Portable Devices atau gunakan EDSDK.",
    "UNSUPPORTED": "Driver belum mendukung perintah USB ini. Gunakan EDSDK resmi.",
}


def problem(code):
    return ValueError(
        ERRORS.get(code, "Perintah kamera gagal.") + " [" + str(code) + "]"
    )


def has_runtime():
    return runtime_status(BRIDGE.parent / "runtime") == VERSION


def target_model(model):
    return model.upper() in {"CANON EOS R50", "EOS R50"}


def detect(preferred="auto"):
    """Enumerasi singkat tanpa sesi foto, EVF atau shutter."""
    if preferred not in ("auto", "usb", "edsdk"):
        raise ValueError("Jalur kamera tidak dikenal")
    if not BRIDGE.is_file():
        return {"error": "SDK_MISSING"}
    choices = (
        (["edsdk", "usb"] if has_runtime() else ["usb"])
        if preferred == "auto"
        else [preferred]
    )
    last = "NO_DEVICE"
    for backend in choices:
        req = dict(v=1, op="probe", requestId=uuid4(), timeoutMs=4000)
        try:
            process = subprocess.run(
                [str(BRIDGE), "--" + backend, str(BRIDGE.parent)],
                cwd=BRIDGE.parent,
                input=(json.dumps(req) + "\n").encode(),
                capture_output=True,
                timeout=5,
                check=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            msg = json.loads(process.stdout)
            if (
                msg.get("type") != "reply"
                or msg.get("requestId") != req["requestId"]
                or msg.get("v") != 1
            ):
                return {"error": "STALE_SESSION"}
            if msg.get("ok"):
                devices = msg["devices"]
                if len(devices) != 1:
                    return {"error": "MULTIPLE"}
                model = devices[0]["model"]
                if not target_model(model):
                    return {"error": "UNSUPPORTED"}
                return dict(model=model, backend=backend)
            last = msg.get("error", "NO_DEVICE")
            if last in ("BUSY", "MULTIPLE"):
                break
        except (OSError, subprocess.SubprocessError, KeyError, TypeError, ValueError):
            last = "TIMEOUT"
    return {"error": last}


def uuid4():
    return str(uuid.uuid4())


def simulator(root):
    stream = None
    seq = 0
    commands = queue.Queue()
    # Pola dasar hanya untuk EVF. Penanda bergerak menghasilkan JPEG baru setiap tick.
    with Image.open(io.BytesIO(chart(0))) as im:
        pattern = im.resize((480, 640))
    next_preview = time.monotonic()

    def read():
        for line in sys.stdin:
            commands.put(json.loads(line))
        commands.put(None)

    threading.Thread(target=read, daemon=True).start()

    def send(**data):
        print(json.dumps(dict(v=1, **data)), flush=True)

    while True:
        try:
            delay = max(0, next_preview - time.monotonic()) if stream else None
            q = commands.get(timeout=delay)
        except queue.Empty:
            next_preview = time.monotonic() + 0.033
            seq += 1
            preview = pattern.copy()
            x = 40 + (seq * 7) % 380
            ImageDraw.Draw(preview).rectangle((x, 565, x + 20, 578), fill="#13836A")
            buf = io.BytesIO()
            preview.save(buf, "JPEG", quality=70)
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
    def __init__(self, sim, backend="usb", autofocus=True):
        if not sim and backend not in ("usb", "edsdk"):
            raise ValueError("Pilih jalur kamera asli")
        self.backend = "sim" if sim else backend
        self.autofocus = autofocus
        self.ready = threading.Event()
        self.fault = None
        self.last_frame = 0.0
        if not sim and not BRIDGE.is_file():
            raise ValueError("Bridge Canon tidak tersedia. Gunakan Manual.")
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        args = (
            [sys.executable]
            + (
                []
                if getattr(sys, "frozen", False)
                else [str(Path(__file__).parent / "studio.py")]
            )
            + ["--sim"]
            if sim
            else [str(BRIDGE), "--" + backend]
        )
        try:
            self._launch(args)
        except OSError as e:
            self.tmp.cleanup()
            raise ValueError(
                "Bridge tidak dapat dijalankan. Ekstrak ulang ZIP lengkap."
            ) from e

    def _launch(self, args):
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
        self.received = 0
        self.thread = threading.Thread(target=self.reader, daemon=True)
        self.thread.start()
        try:
            devices = self.request("probe").get("devices", [])
            if not devices:
                raise problem("NO_DEVICE")
            if len(devices) != 1:
                raise problem("MULTIPLE")
            device = devices[0]
            self.model = device["model"]
            if self.backend != "sim" and not target_model(self.model):
                raise ValueError("Model kamera belum didukung. Pilih Foto Manual.")
            opened = self.request("connect", deviceId=device["id"])
            self.battery = opened.get("battery", -1)
            self.iso = opened.get("iso", -1)
            self.options = opened.get("isoChoices", [])
            self.request("live.start")
            if not self.ready.wait(11) or not self.frame or not self.stream:
                raise problem(self.fault or "EVF_TIMEOUT")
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
                    if (
                        self.stream
                        and obj["streamId"] == self.stream
                        and obj["seq"] > self.seq
                    ):
                        data = base64.b64decode(obj["jpegBase64"], validate=True)
                        if not 4 < len(data) <= 2_500_000 or not data.startswith(
                            b"\xff\xd8\xff"
                        ):
                            raise problem("INVALID_JPEG")
                        # Bridge membatasi dimensi tiap EVF. Sampel 1, 31, 61, ...
                        # berdasarkan jumlah yang diterima, bukan seq dari perangkat.
                        if self.received % 30 == 0:
                            with Image.open(io.BytesIO(data), formats=["JPEG"]) as im:
                                if im.width * im.height > 16_000_000:
                                    raise problem("INVALID_JPEG")
                                im.verify()
                        self.received += 1
                        self.frame = obj["jpegBase64"]
                        self.seq = obj["seq"]
                        self.last_frame = time.monotonic()
                        self.ready.set()
                elif obj["type"] == "state":
                    if obj.get("state") in ("fault", "disconnected"):
                        self.fault = obj.get("error", "DISCONNECTED")
                        break
                else:
                    self.events.put_nowait(obj)
        except (
            ValueError,
            TypeError,
            KeyError,
            queue.Full,
            OSError,
            Image.DecompressionBombError,
        ):
            self.fault = "INVALID_JPEG"
        finally:
            self.stream = None
            if hasattr(self, "ready"):
                self.ready.set()
            if not self.events.full():
                self.events.put_nowait(None)

    def measure_fps(self):
        """Diagnostik tanpa sesi kru, hanya hitung event EVF baru selama 2 detik."""
        start = time.monotonic()
        initial = self.received
        time.sleep(2)
        count = self.received - initial
        elapsed = time.monotonic() - start
        if not self.stream:
            raise problem(self.fault or "DISCONNECTED")
        if not count:
            raise problem("EVF_TIMEOUT")
        return count / elapsed

    def latest(self):
        if not self.stream:
            raise problem(self.fault or "DISCONNECTED")
        if time.monotonic() - self.last_frame > 12:
            raise problem("EVF_TIMEOUT")
        return self.frame

    def next(self):
        try:
            e = self.events.get(timeout=30)
        except queue.Empty:
            raise problem("TIMEOUT") from None
        if not e:
            raise problem(getattr(self, "fault", None) or "DISCONNECTED")
        return e

    def request(self, op, **kw):
        rid = uuid4()
        if op == "live.start":
            self.stream = rid
        self.proc.stdin.write(
            (
                json.dumps(dict(v=1, op=op, requestId=rid, timeoutMs=25000, **kw))
                + "\n"
            ).encode()
        )
        self.proc.stdin.flush()
        e = self.next()
        if e.get("type") != "reply" or e.get("requestId") != rid or not e.get("ok"):
            raise problem(e.get("error", "STALE_SESSION"))
        return e

    def settings(self):
        levels = {0: "Auto"}
        for i, values in enumerate(
            (
                (100, 125, 160),
                (200, 250, 320),
                (400, 500, 640),
                (800, 1000, 1250),
                (1600, 2000, 2500),
                (3200, 4000, 5000),
                (6400, 8000, 10000),
                (12800, 16000, 20000),
                (25600, 32000, 40000),
                (51200, 64000, 80000),
            )
        ):
            levels.update(
                {72 + i * 8 + d: str(n) for d, n in zip((0, 3, 5), values, strict=True)}
            )
        return dict(
            model=self.model,
            battery=self.battery,
            iso=self.iso,
            options=[
                dict(code=x, label=levels[x]) for x in self.options if x in levels
            ],
        )

    def adjust(self, action, value=None):
        if self.backend != "edsdk":
            raise problem("UNSUPPORTED")
        if action == "focus":
            self.request("focus")
        elif action == "iso" and type(value) is int and value in self.options:
            self.iso = self.request("iso", value=value)["iso"]
        else:
            raise problem("UNSUPPORTED")
        return self.settings()

    def capture(self, session):
        cap = uuid4()
        self.request(
            "capture",
            sessionId=session,
            captureId=cap,
            autofocus=getattr(self, "autofocus", True),
        )
        e = self.next()
        if (
            e.get("type") != "downloaded"
            or e.get("captureId") != cap
            or e.get("sessionId") != session
            or e.get("fileToken") != cap + ".jpg"
        ):
            raise problem(e.get("error", "STALE_SESSION"))
        p = self.root / (cap + ".jpg")
        if p.is_symlink() or not 0 < p.stat().st_size == e["bytes"] <= 64000000:
            raise ValueError("Ukuran JPEG tidak sesuai")
        data = p.read_bytes()
        with Image.open(io.BytesIO(data), formats=["JPEG"]) as im:
            if im.width * im.height > 50000000 or min(im.size) < 80:
                raise problem("INVALID_JPEG")
            im.load()
        p.unlink()
        return data

    def close(self):
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=2)
        except (OSError, subprocess.TimeoutExpired):
            self.proc.kill()
            self.proc.wait()
        self.thread.join(timeout=1)
        self.proc.stdout.close()
        self.tmp.cleanup()
