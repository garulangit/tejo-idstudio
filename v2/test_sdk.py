"""Semua fixture CI sintetis, tanpa materi Canon."""

import hashlib
import json
import struct
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import camera
import sdk_package as sdk
from studio import Worker


class Package(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.dest = self.root / "runtime"
        self.src = self.root / "sdk.zip"
        header = bytearray(256)
        header[:2] = b"MZ"
        struct.pack_into("<I", header, 60, 128)
        header[128:134] = b"PE\0\0\x64\x86"
        struct.pack_into("<HH", header, 150, 0x2000, 0x20B)
        self.blobs = {name: bytes(header) + name.encode() for name in sdk.PINS}
        patcher = patch.object(
            sdk,
            "PINS",
            {n: hashlib.sha256(b).hexdigest() for n, b in self.blobs.items()},
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        self.files = {"example/EDSDK_64/Dll/" + n: b for n, b in self.blobs.items()}

    def package(self, files):
        with zipfile.ZipFile(self.src, "w") as archive:
            for name, data in files.items():
                archive.writestr(name, data)
        sdk.install(self.src, self.dest)

    def test_pair_and_rollback(self):
        self.package(
            {
                **self.files,
                "example/EDSDK/Dll/EDSDK.dll": b"x86",
                "sample/run.exe": b"ignored",
            }
        )
        self.assertEqual(sorted(f.name for f in self.dest.iterdir()), sorted(sdk.PINS))
        self.assertEqual(sdk.runtime_status(self.dest), sdk.VERSION)
        name = next(iter(self.files))
        for bad, err in [
            (self.files[name] + b"!", "SDK_HASH"),
            (self.files[name].replace(b"\x64\x86", b"\x4c\x01"), "SDK_ARCH"),
        ]:
            with self.assertRaisesRegex(ValueError, err):
                self.package({**self.files, name: bad})
            self.assertEqual(sdk.runtime_status(self.dest), sdk.VERSION)
        (self.dest / "EDSDK.dll").write_bytes(b"wrong")
        self.assertEqual(sdk.runtime_status(self.dest), "invalid")

    def test_reject_ambiguous_invalid_or_unsafe(self):
        for name in [
            "../escape",
            "bad\\..\\file",
            "C:/foo",
            "/root",
            "Other/EDSDK_64/Dll/EDSDK.dll",
            "EXAMPLE/EDSDK_64/DLL/edsdk.dll",
        ]:
            with self.assertRaises(ValueError):
                self.package({**self.files, name: b"extra"})
        with self.assertRaises(ValueError):
            self.package({"EDSDK/Dll/EDSDK.dll": b"32 bit"})
        self.src.write_bytes(b"invalid")
        with self.assertRaisesRegex(ValueError, "SDK_ZIP"):
            sdk.install(self.src, self.dest)
        self.assertFalse(self.dest.exists())
        self.assertFalse((self.root / "escape").exists())

    def test_no_import_or_probe_during_session(self):
        w = Worker()
        w.camera = object()
        for op in ["importSdk", "detect", "checkCamera"]:
            with self.assertRaisesRegex(ValueError, "Selesaikan"):
                w.call(op, {})

    def test_detection_backend_priority(self):
        attempts = []

        def run(cmd, **kw):
            attempts.append(cmd[1])
            q = json.loads(kw["input"])
            return SimpleNamespace(
                stdout=json.dumps(
                    dict(
                        type="reply",
                        requestId=q["requestId"],
                        v=1,
                        ok=cmd[1] == "--usb",
                        devices=[dict(model="Canon EOS R50")],
                        error="NO_DEVICE",
                    )
                )
            )

        with (
            patch.object(camera, "BRIDGE", Path(__file__)),
            patch.object(camera, "has_runtime", return_value=True),
            patch("camera.subprocess.run", side_effect=run),
        ):
            self.assertEqual(camera.detect()["backend"], "usb")
            self.assertEqual(attempts, ["--edsdk", "--usb"])
            attempts.clear()
            self.assertEqual(camera.detect("edsdk")["error"], "NO_DEVICE")
            self.assertEqual(attempts, ["--edsdk"])
        self.assertFalse(camera.target_model("EOS R50V"))
