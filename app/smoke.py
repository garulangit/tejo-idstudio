"""Uji paket melalui server asli. Tidak menyentuh kegiatan pengguna."""

import json
import time
from http.client import HTTPConnection

from .core import require, uid


def smoke(port, token):
    def request(action=None, /, **data):
        conn = HTTPConnection("127.0.0.1", port, timeout=45)
        try:
            if action:
                conn.request(
                    "POST",
                    "/api/" + action,
                    json.dumps({"data": data, "key": uid()}),
                    {"Content-Type": "application/json", "x-studio": token},
                )
            else:
                conn.request("GET", "/")
            response = conn.getresponse()
            raw = response.read()
            if response.status != 200:
                detail = (
                    json.loads(raw)
                    if response.status in (409, 422, 500)
                    else "Cek konfigurasi server."
                )
                raise ValueError(f"Gagal memeriksa {action} ({response.status}) {detail}")
            return json.loads(raw) if action else raw
        finally:
            conn.close()

    def wait(predicate):
        for _ in range(240):
            state = request("state")
            if predicate(state):
                return state
            time.sleep(0.25)
        raise TimeoutError("Pemeriksaan paket melebihi waktu.")

    require(b"TJ ID Studio" in request())
    request("open", name="Verifikasi", demo=True)
    require(request("preflight")["templates"] == 3)
    id = request(
        "save", person={"nik": "000023", "name": "KRU UJI", "position": "STAF", "operator": "AMI"}
    )
    request("checkin", ids=[id])
    a = request("state")["people"][0]
    request("queue", id=a["aid"], state="called")
    sid = request("start", id=a["aid"], revision=1)
    shot = request("manual", sid=sid)
    crop = request("suggest", id=shot)["crop"]
    request("session_action", sid=sid, action="drain")
    wait(lambda s: s["session"]["state"] == "review")
    p = request("preview", sid=sid, id=shot, crops={"front": crop, "board": crop})
    require(p["board"]["ppi"] > 300 and p["front"]["image"])
    request("approve", sid=sid, id=shot, token=p["token"], confirmed=True, nik="000023")
    result = wait(lambda s: s["people"][0]["output"] in ("failed", "ready"))
    require(result["people"][0]["output"] == "ready", "Render gagal.")
    request("schedule", kind="backup")
    result = wait(lambda s: s["tasks"][0]["state"] in ("failed", "ready"))
    require(result["archives"], "Backup gagal.")
    request(
        "schedule", kind="restore", options={"file": result["archives"][0], "name": "Pemulihan"}
    )
    require(
        wait(lambda s: s["tasks"][0]["state"] in ("failed", "ready"))["tasks"][0]["state"]
        == "ready",
        "Restore gagal.",
    )
