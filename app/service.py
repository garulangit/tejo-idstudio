import base64
import json
from io import BytesIO

from renderer import render as rr
from tools.simulate import chart

from .backup import reconcile
from .capture import Camera
from .core import Store, require
from .design import IMPACT, Design
from .people import People
from .production import Production
from .workers import Tasks


class Studio(Tasks, Production, Design, Camera, People, Store):
    def __init__(self, root, demo, live=False, destination=None):
        super().__init__(root, demo)
        self.destination = destination or self.root / "Backups"
        self.destination.mkdir(parents=True, exist_ok=True)
        with self.tx():
            reconcile(self)
        self.init_camera(live)
        if live:
            self.start_worker()

    def close(self):
        if getattr(self, "observer", None):
            self.stop.set()
            self.observer.stop()
            self.observer.join()
            self.monitor.join()
            self.worker.join()
        super().close()

    def state(self):
        return dict(
            super().state(),
            impact=IMPACT.is_file(),
            people=self.roster(),
            **self.camera_state(),
            **self.task_state(),
        )

    def sample(self):
        with rr.render(
            "front",
            {"name": "KRU UJI", "position": "PRAMUDI", "nik": "000001"},
            BytesIO(chart(1)),
            preview=True,
        ) as d:
            return base64.b64encode(d[0].get_pixmap().tobytes("png")).decode()

    def call(self, action, data, key):
        actions = {
            **{
                k: getattr(self, k)
                for k in [
                    "folder",
                    "recap",
                    "schedule",
                    "control",
                    "interval",
                    "retry",
                    "template",
                    "calibrate",
                    "suggest",
                    "preview",
                    "approve",
                    "retake",
                    "gallery",
                    "thumb",
                    "start",
                    "manual",
                    "link",
                    "session_action",
                    "history",
                    "save",
                    "preview_import",
                    "commit_import",
                    "checkin",
                    "queue",
                ]
            },
            "state": self.state,
            "preflight": self.preflight,
            "sample": self.sample,
        }
        require(action in actions, "Perintah tidak dikenal.")
        with self.tx():
            cached = self.one("select result from requests where id=?", key)
            if cached:
                return json.loads(cached["result"])
            result = actions[action](**data)
            if action not in (
                "state",
                "gallery",
                "template",
                "calibrate",
                "preview",
                "suggest",
                "thumb",
                "history",
                "preflight",
                "sample",
            ):
                self.db.execute("insert into requests values(?,?)", (key, json.dumps(result)))
            return result
