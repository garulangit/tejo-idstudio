"""Usulan per revisi aktif. Tidak menyimpan landmark atau menebak identitas."""

import base64
import json
from uuid import uuid4

import framing
from identity import require


def schema(p):
    p.db.executescript("""
        create table if not exists framing_options(id integer primary key check(id=1), data text not null);
        create table if not exists framing_proposal(id text primary key references revision,
          token text not null, crop text, reason text not null, at text default current_timestamp);
        create table if not exists framing_history(id text primary key references revision,
          previous text, action text not null, at text default current_timestamp);
    """)


def options(p):
    row = p.q("select data from framing_options where id=1").fetchone()
    if row:
        try:
            return framing.settings(json.loads(row[0]))
        except (ValueError, TypeError):
            pass
    return framing.DEFAULTS.copy()


def status(p):
    return {
        n: dict(token=token, reason=reason or "", action=action, undo=bool(previous))
        for n, token, reason, action, previous in p.q("""
        select e.n,f.token,f.reason,g.action,g.previous from employee e
        left join framing_proposal f on f.id=e.active
        left join framing_history g on g.id=e.active
        where f.id is not null or g.id is not null""")
    }


def record(p, key, before, action):
    p.q(
        "insert into framing_history(id,previous,action) values(?,?,?)",
        (key, json.dumps(before) if before else None, action),
    )


def inherit(p, old, new):
    p.q(
        "insert into framing_history(id,previous,action) select ?,previous,action from framing_history where id=?",
        (new, old),
    )


def current(p, n, key):
    row = p.q(
        """select r.d,r.h,r.c from revision r join employee e on e.n=r.n and e.active=r.id
        join asset a on a.n=e.n and a.h=r.h where e.n=? and r.id=? and e.d=r.d""",
        (n, key),
    ).fetchone()
    require(row, "Revisi atau pemilik berubah. Pilih ulang.")
    return row


def analyze(p, n, key, trial=None):
    _, h, old = current(p, n, key)
    opts = framing.settings(trial) if trial is not None else options(p)
    require(opts["enabled"], "Aktifkan Auto Center di Pengaturan")
    before = json.loads(old)
    try:
        after, reason = framing.safe_proposal(
            p.original(h), before, opts, p.photo_layout(n)
        )
    except (OSError, ValueError):
        after, reason = before, "Periksa integritas foto dan template"
    if trial is None:
        with p.db:
            p.q(
                "insert or replace into framing_proposal(id,token,crop,reason) values(?,?,?,?)",
                (key, uuid4().hex, None if reason else json.dumps(after), reason),
            )
    return after, reason


def proposal(p, item):
    row = p.q(
        "select crop from framing_proposal where id=? and token=? and reason='' ",
        (item["id"], item["token"]),
    ).fetchone()
    require(row and row[0], "Usulan berubah atau perlu tinjau")
    return json.loads(row[0])


def compare(p, a):
    n, key = a["uid"], a["id"]
    d, h, old = current(p, n, key)
    if "trial" in a:
        after, reason = analyze(p, n, key, a["trial"])
        if reason:
            return dict(reason=reason)
    else:
        after = proposal(p, a)
    data = p.original(h)
    result = []
    for crop in (json.loads(old), after):
        images = []
        for j, kind in enumerate(("front", "board")):
            doc, ppi = p.proof(n, kind, json.loads(d), data, crop[j])
            with doc:
                images.append(
                    dict(
                        ppi=ppi,
                        jpg=base64.b64encode(
                            doc[0].get_pixmap(dpi=100).tobytes("jpg")
                        ).decode(),
                    )
                )
        result.append(images)
    return dict(pairs=result)


def apply(p, items, undo):
    require(items and len(items) == len({i["uid"] for i in items}), "Pilih kru unik")

    def prepare(item):
        n, key = item["uid"], item["id"]
        d, h, old = current(p, n, key)
        if undo:
            row = p.q(
                "select previous from framing_history where id=?", (key,)
            ).fetchone()
            require(row and row[0], "Riwayat Auto Center tidak tersedia")
            crop = json.loads(row[0])
        else:
            crop = proposal(p, item)
        return n, d, h, json.loads(old), crop

    if not undo:
        require(options(p)["enabled"], "Aktifkan Auto Center di Pengaturan")
    # Validasi seluruh batch sebelum membuat titik pemulihan. Worker satu penulis.
    prepared = [prepare(item) for item in items]
    count = sum(old != crop for _, _, _, old, crop in prepared)
    backup = p.backup(p.root, checkpoint=True) if count else None
    action = "Dipulihkan" if undo else "Diterapkan"
    with p.db:
        p.q("begin immediate")
        if not undo:
            require(options(p)["enabled"], "Aktifkan Auto Center di Pengaturan")
        require([prepare(item) for item in items] == prepared, "Tinjau ulang crop")
        for item, (n, d, h, old, crop) in zip(items, prepared, strict=True):
            if old == crop:
                if not undo:
                    p.q("delete from framing_proposal where id=?", (item["id"],))
                continue
            p.original(h)
            key = uuid4().hex
            p.q(
                "insert into revision values(?,?,?,?,?)",
                (key, n, d, h, json.dumps(crop)),
            )
            p.stamp_photo(n, key)
            record(p, key, None if undo else old, action)
            p.q("update employee set active=? where n=?", (key, n))
            p.q("insert into job(id,state) values(?,'Antre')", (key,))
            p.q("insert into audit(event,n) values(?,?)", ("Auto Center " + action, n))
        if count:
            p.q("update project set saved=current_timestamp")
    return dict(backup=backup, count=count, skipped=len(items) - count)


def command(p, op, a):
    require(not p.active and not p.watch, "Selesaikan sesi atau pantauan foto")
    if op == "aiSettings":
        values = framing.settings(a["values"])
        with p.db:
            p.q(
                "insert or replace into framing_options values(1,?)",
                (json.dumps(values),),
            )
    elif op == "aiAnalyze":
        _, reason = analyze(p, a["uid"], a["id"])
        return dict(reason=reason)
    elif op == "aiCompare":
        return compare(p, a)
    elif op in ("aiApply", "aiUndo"):
        require(a.get("confirmed") is True, "Konfirmasi perubahan crop")
        return apply(p, a["items"], op == "aiUndo")
