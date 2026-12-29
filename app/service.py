from .people import People
from .core import Store, require
from tools.simulate import chart
from renderer import render as rr
from io import BytesIO
import base64, json


class Studio(People, Store):
    def state(self):
        return dict(super().state(), people=self.roster())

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
                for k in "history save preview_import commit_import checkin queue".split()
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
            if action not in ("state", "preflight", "sample"):
                self.db.execute(
                    "insert into requests values(?,?)", (key, json.dumps(result))
                )
            return result
