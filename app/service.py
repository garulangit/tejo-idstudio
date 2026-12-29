import base64
import json
from io import BytesIO

from renderer import render as rr
from tools.simulate import chart

from .assets import verify_assets
from .backup import reconcile
from .capture import Camera
from .core import Store, canonical, digest, require
from .design import IMPACT, Design
from .people import People
from .production import Production
from .workers import Tasks


class Studio(Tasks, Production, Design, Camera, People, Store):
    def __init__(self, root, demo, live=False, destination=None):
        verify_assets()
        super().__init__(root, demo)
        self.destination = destination or self.root / "Backups"
        try:
            self.destination.mkdir(parents=True, exist_ok=True)
            with self.tx():
                reconcile(self)
            self.init_camera(live)
            if live:
                self.start_worker()
        except BaseException:
            self.close()
            raise

    def close(self):
        if getattr(self, "observer", None):
            self.stop.set()
            self.observer.stop()
            for thread in [
                self.observer,
                getattr(self, "monitor", None),
                getattr(self, "worker", None),
            ]:
                if thread and thread.is_alive():
                    thread.join()
        super().close()

    def state(self):
        return dict(
            super().state(),
            templateVersion=self.template()["version"],
            boardEdition=self.template()["mapping"]["templates"]["board"].get("revision", "1.0"),
            impact=IMPACT.is_file(),
            people=self.roster(),
            previous=self.rows(
                """select e.id,e.nik,e.name,e.revision,max(a.day) day from employee e join attendance a on a.employee_id=e.id
            where a.day<? and e.active=1 and a.state in ('called','waiting','retake') and not exists(select 1 from attendance b where b.employee_id=e.id and b.day>a.day)
            and not exists(select 1 from approval p where json_extract(p.identity_json,'$.id')=e.id and p.revoked_utc is null) group by e.id""",
                super().state()["day"],
            ),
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
                    "arrive",
                    "draft",
                    "acknowledge",
                    "transfer_test",
                    "upgrade_board",
                    "board_revision",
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
                    "reuse",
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
            fingerprint = digest(canonical([action, data]).encode())
            cached = self.one("select result from requests where id=?", key)
            if cached:
                saved = json.loads(cached["result"])
                require(
                    isinstance(saved, dict) and saved.get("fingerprint") == fingerprint,
                    "Permintaan berbeda menggunakan kunci yang sama.",
                )
                return saved["value"]
            result = actions[action](**data)
            if action not in (
                "board_revision",
                "draft",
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
                    "insert into requests values(?,?)",
                    (key, canonical({"fingerprint": fingerprint, "value": result})),
                )
            return result
