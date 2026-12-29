from .design import Design, IMPACT
from .capture import Camera
from .people import People
from .core import Store, require
from tools.simulate import chart
from renderer import render as rr
from io import BytesIO
import base64, json


class Studio(Design, Camera, People, Store):
    def __init__(self, root, demo, live=False):
        super().__init__(root, demo)
        self.init_camera(live)

    def close(self):
        if getattr(self, "observer", None):
            self.stop.set()
            self.observer.stop()
            self.observer.join()
            self.monitor.join()
        super().close()

    def state(self):
        return dict(
            super().state(),
            impact=IMPACT.is_file(),
            people=self.roster(),
            **self.camera_state(),
        )

    def sample(self):
        with rr.render(
            "front",
            dict(name="KRU UJI", position="PRAMUDI", nik="000001"),
            BytesIO(chart(1)),
            preview=True,
        ) as d:
            return base64.b64encode(d[0].get_pixmap().tobytes("png")).decode()

    def call(self, action, data, key):
        actions = {
            **{
                k: getattr(self, k)
                for k in "template calibrate suggest preview approve retake gallery thumb start manual link session_action history save preview_import commit_import checkin queue".split()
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
                self.db.execute(
                    "insert into requests values(?,?)", (key, json.dumps(result))
                )
            return result
