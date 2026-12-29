"""Exercise the extracted Windows bridge in an isolated test directory."""

import base64
import json
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import closing
from pathlib import Path

import camera


def probe(backend):
    request = dict(v=1, requestId=camera.uuid4(), timeoutMs=5000, op="probe")
    run = subprocess.run(
        [str(camera.BRIDGE), "--" + backend, str(camera.BRIDGE.parent)],
        cwd=camera.BRIDGE.parent,
        input=(json.dumps(request) + "\n").encode(),
        stdout=subprocess.PIPE,
        timeout=12,
        check=True,
    )
    reply = json.loads(run.stdout)
    assert reply["requestId"] == request["requestId"] and reply["type"] == "reply"
    return reply


def check(root):
    camera.BRIDGE = root / "bridge.exe"
    shutil.copy2(sys.argv[1], camera.BRIDGE)
    assert probe("edsdk")["error"] == "SDK_MISSING"
    usb = probe("usb")
    if usb["ok"]:
        assert usb["devices"][0]["model"] == "Canon EOS R50"
    else:
        assert usb["error"] in ("NO_DEVICE", "WPD", "UNSUPPORTED", "BUSY", "MULTIPLE")
    print("::notice::USB probe " + usb.get("error", "R50 detected"))
    (root / "runtime").mkdir()
    shutil.copy2(sys.argv[2], root / "runtime" / "EDSDK.dll")
    preview, photo = root / "preview.jpg", root / "photo.jpg"
    shutil.copy2("sample/Photos/000001.jpg", preview)
    shutil.copy2("sample/Photos/000002.jpg", photo)
    assert preview.read_bytes() != photo.read_bytes()
    with closing(camera.Camera(False, "edsdk")) as cam:
        assert cam.model == "Canon EOS R50 TEST" and cam.battery == 85
        assert base64.b64decode(cam.latest()) == preview.read_bytes()
        session = camera.uuid4()
        assert cam.capture(session) == photo.read_bytes()
        seq = cam.seq
        for _ in range(40):
            if cam.seq > seq:
                break
            time.sleep(0.05)
        assert cam.seq > seq
        cam.autofocus = False
        assert cam.capture(session) == photo.read_bytes()
    assert (root / "restored.txt").read_text() == "OK"
    print("::notice::PASS bridge.exe synthetic ABI, EVF, JPEG, retake, restore")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="TJ bridge ") as directory:
        check(Path(directory))
