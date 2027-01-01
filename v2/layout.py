"""Template lokal. Semua ukuran dalam mm, kecuali ukuran huruf dalam pt."""

import base64
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageDraw, ImageOps

import autocenter
import framing
from identity import require
from renderer import render as R

PT = 72 / 25.4
KINDS = ("front", "board", "back")
FONTS = {
    "Poppins": "Poppins/Poppins_400Regular.ttf",
    "Poppins Bold": "Poppins/Poppins_700Bold.ttf",
    "Oswald Bold": "Oswald/Oswald_700Bold.ttf",
}
LIMIT = 32 * 1024 * 1024
FIELDS = ("nik", "nama", "jabatan", "operator", "divisi", "nama_cetak", "uuid")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pack(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


def font(name):
    require(name in FONTS, "Font tidak tersedia")
    return R.ROOT / "Templates" / "Fonts" / FONTS[name]


def schema(db):
    with db:
        q = db.execute
        q("begin immediate")
        q("create table media(hash text primary key, data blob not null)")
        q(
            "create table layouts(id text primary key, spec text not null, created text default current_timestamp)"
        )
        q("create table draft(id integer primary key check(id=1),spec text)")
        q(
            "create table assigned(n text primary key references employee, layout text references layouts)"
        )
        q(
            "create table rendered(id text primary key references revision, layout text references layouts)"
        )
        q("pragma user_version=4")


def initial():
    spec = dict(schema=1, name="Duplikat preset 2.4", units="mm", pages={})
    for k in KINDS:
        w, h = R.M["templates"][k]["size_mm"]
        # Sudut kuning di depan lebih sempit dari area terang di Board.
        width, height = (30.5, 2.1) if k == "front" else (46, 2.5)
        layers = (
            []
            if k == "back"
            else [
                dict(
                    type="field",
                    value="{uuid}",
                    x=w - width - 0.6,
                    y=h - height - 0.1,
                    w=width,
                    h=height,
                    pt=4.2 if k == "front" else 5,
                    min=3.5 if k == "front" else 5,
                    font="Poppins",
                    align="right",
                    color="#31383e",
                    opacity=0.4,
                )
            ]
        )
        spec["pages"][k] = dict(asset="preset", page=0, w=w, h=h, layers=layers)
    return spec


def inspect(data):
    require(0 < len(data) <= LIMIT, "Maksimal 32 MB per aset")
    if data.startswith(b"%PDF-"):
        with R.pdf.open(stream=data, filetype="pdf") as doc:
            require(
                not doc.needs_pass
                and not doc.is_repaired
                and 1 <= len(doc) <= 40
                and doc.xref_length() < 30000,
                "PDF rusak, terkunci atau terlalu kompleks",
            )
            for i in range(1, doc.xref_length()):
                obj = doc.xref_object(i)
                require(
                    not re.search(
                        r"/(JS|JavaScript|AA|OpenAction|Launch|EmbeddedFile|RichMedia|URI|XFA|AcroForm|GoToR|SubmitForm|Annots)\b",
                        obj,
                    ),
                    "Ekspor PDF datar tanpa tautan, anotasi atau skrip",
                )
            pages = []
            for page in doc:
                w, h = page.rect.width / PT, page.rect.height / PT
                require(5 <= min(w, h) and max(w, h) <= 600, "Periksa ukuran PDF")
                preview = page.get_pixmap(
                    matrix=R.pdf.Matrix(130 / max(w, h) / PT, 130 / max(w, h) / PT)
                )
                pages.append(
                    dict(
                        w=w,
                        h=h,
                        thumbnail=base64.b64encode(preview.tobytes("png")).decode(),
                    )
                )
            return pages
    with Image.open(io.BytesIO(data), formats=["JPEG", "PNG"]) as im:
        require(
            im.width * im.height <= 40000000 and getattr(im, "n_frames", 1) == 1,
            "Gambar terlalu besar atau bergerak",
        )
        w, h = ImageOps.exif_transpose(im).size
        return [dict(w=w * 25.4 / 300, h=h * 25.4 / 300, px=w, py=h)]


def media(p, key):
    r = p.q("select data from media where hash=?", (key,)).fetchone()
    require(r and sha(r[0]) == key, "Aset hilang atau berubah")
    return r[0]


def assets(spec):
    return {
        a["asset"]
        for page in spec["pages"].values()
        for a in [page, *page["layers"]]
        if a.get("asset") and a["asset"] not in ("preset", "blank")
    }


def validate(spec):
    require(
        set(spec) == {"name", "schema", "units", "pages"}
        and spec["schema"] == 1
        and spec["units"] == "mm"
        and set(spec["pages"]) == set(KINDS)
        and 0 < len(spec["name"].strip()) <= 80,
        "Format template tidak didukung",
    )
    for key in assets(spec):
        require(re.fullmatch("[0-9a-f]{64}", key), "Referensi aset salah")
    for k, page in spec["pages"].items():
        require(
            set(page) == {"w", "h", "asset", "page", "layers"}
            and 5 <= min(page["w"], page["h"])
            and max(page["w"], page["h"]) <= 600
            and len(page["layers"]) <= 60,
            "Ukuran halaman atau lapisan salah",
        )
        if page["asset"] == "preset":
            require(
                [page["w"], page["h"]] == R.M["templates"][k]["size_mm"],
                "Ukuran preset terkunci",
            )
        ids = 0
        for item in page["layers"]:
            require(
                set(item)
                <= set(
                    "type x y w h rotation value pt min font align color opacity spacing hidden locked asset radius border fitX fitY".split()
                ),
                "Properti tidak dikenal",
            )
            require(
                item["type"] in ("field", "fixed", "image", "photo")
                and item.get("rotation", 0) in (0, 90, 180, 270),
                "Lapisan atau rotasi salah",
            )
            for axis, dim in (("x", "w"), ("y", "h")):
                require(
                    0 <= item[axis]
                    and item[dim] > 0
                    and item[axis] + item[dim] <= page[dim] + 0.001,
                    "Lapisan di luar halaman",
                )
            require(
                k != "back" or item["type"] in ("fixed", "image"),
                "Belakang harus statis",
            )
            if item["type"] in ("field", "fixed"):
                require(
                    0 < len(item["value"]) <= 300
                    and 3 <= item.get("min", 5) <= item["pt"] <= 200
                    and 0 < item.get("opacity", 1) <= 1,
                    "Periksa isi, ukuran atau opasitas",
                )
                font(item["font"])
                require(re.fullmatch("#[a-fA-F0-9]{6}", item["color"]), "Warna salah")
                if item["type"] == "field":
                    require(
                        not re.search(
                            "[{}]",
                            re.sub(
                                r"\{(" + "|".join(FIELDS) + r")\}", "", item["value"]
                            ),
                        ),
                        "Variabel tidak dikenal",
                    )
                    if not item.get("hidden"):
                        ids += item["value"].count("{uuid}")
        require(
            k == "back" or ids == 1,
            "Gunakan tepat satu UUID lengkap pada setiap depan dan Board",
        )


def base_document(p, k, page):
    key = page["asset"]
    w, h = page["w"] * PT, page["h"] * PT
    if key == "preset":
        return R.pdf.open(R.source(R.M["templates"][k])), 9999
    if key != "blank":
        data = media(p, key)
        if data.startswith(b"%PDF-"):
            doc = R.pdf.open(stream=data, filetype="pdf")
            i = page["page"]
            require(0 <= i < len(doc), "Nomor halaman salah")
            doc.select([i])
            pg = doc[0]
            if pg.rotation:
                pg.remove_rotation()
            require(
                abs(pg.rect.width - w) < 0.01 and abs(pg.rect.height - h) < 0.01,
                "Ukuran PDF harus asli",
            )
            return doc, 9999
    doc = R.pdf.open()
    pg = doc.new_page(width=w, height=h)
    if key == "blank":
        return doc, 9999
    with Image.open(io.BytesIO(data)) as src:
        im = ImageOps.exif_transpose(src)
        require(abs(im.width / im.height - w / h) < 0.001, "Pertahankan rasio gambar")
        buf = io.BytesIO()
        if im.mode == "CMYK":
            im = im.convert("RGB")
        im.save(buf, "PNG")
        pg.insert_image(pg.rect, stream=buf.getvalue())
        return doc, im.width * 72 / w


def typeset(pg, item, rect, fields):
    text = item["value"]
    if item["type"] == "field":

        def fill(match):
            value = fields[match[1]]
            require(value, "Nilai kosong untuk " + match[1])
            return value

        text = re.sub(r"\{(\w+)\}", fill, text)
    name = item["font"]
    file = font(name)
    f = R.pdf.Font(fontfile=str(file))
    require(all(f.has_glyph(ord(ch)) for ch in text), "Glyph tidak tersedia di " + name)
    rot = item.get("rotation", 0)
    w, h = (rect.height, rect.width) if rot % 180 else (rect.width, rect.height)
    spacing = item.get("spacing", 0)
    require(0 <= spacing <= 10, "Spasi di luar rentang")
    size = min(
        item["pt"],
        (w - spacing * (len(text) - 1)) / f.text_length(text, fontsize=1),
        h / (f.ascender - f.descender),
    )
    require(
        size >= item.get("min", 5),
        "Teks meluap. Perlebar bidang atau kurangi ukuran minimum",
    )
    width = f.text_length(text, fontsize=size) + spacing * (len(text) - 1)
    offset = (w - width) * {"left": 0, "center": 0.5, "right": 1}[
        item.get("align", "left")
    ]
    y = (h - (f.ascender - f.descender) * size) / 2 + f.ascender * size
    color = tuple(bytes.fromhex(item["color"][1:]))
    for part in list(text) if spacing else [text]:
        x0, y0 = {
            0: (offset, y),
            90: (y, w - offset),
            180: (w - offset, h - y),
            270: (h - y, offset),
        }[rot]
        pg.insert_text(
            (rect.x0 + x0, rect.y0 + y0),
            part,
            fontname="Tejo" + name.replace(" ", ""),
            fontfile=str(file),
            fontsize=size,
            rotate=rot,
            color=tuple(v / 255 for v in color),
            fill_opacity=item.get("opacity", 1),
        )
        offset += f.text_length(part, fontsize=size) + spacing


def render(p, spec, k, n, d, b, crop, preview, legacy):
    if not spec:
        return legacy(k, d, b, crop, preview)
    page = spec["pages"][k]
    if page["asset"] == "preset" and k != "back":
        original, ppi = legacy(k, d, b, crop, preview)
        # Preset lama sudah memangkas font. Buka kembali PDF agar MuPDF
        # tidak memakai subset NIK untuk glif UUID dan teks isian baru.
        with original:
            doc = R.pdf.open(stream=original.tobytes(), filetype="pdf")
    else:
        doc, ppi = base_document(p, k, page)
    pg = doc[0]
    fields = dict(zip(FIELDS, [*d[:5], d[5] or d[1], n], strict=True))
    for item in page["layers"]:
        if item.get("hidden"):
            continue
        rect = R.rect([item[a] * PT for a in ("x", "y", "w", "h")])
        if item["type"] in ("fixed", "field"):
            typeset(pg, item, rect, fields)
            continue
        logo = item["type"] == "image"
        raw = media(p, item["asset"]) if logo else b
        with Image.open(io.BytesIO(raw), formats=["JPEG", "PNG"]) as src:
            z, x, y, a = (1, 0.5, 0.5, 0) if logo else crop[:4]
            require(
                1 <= z <= 5 and 0 <= x <= 1 and 0 <= y <= 1 and a in (0, 90, 180, 270),
                "Crop salah",
            )
            im = ImageOps.exif_transpose(src).rotate(
                -a - item.get("rotation", 0), expand=True
            )
            ratio = min(im.width / rect.width, im.height / rect.height) / z
            if not logo:
                ppi = min(ppi, ratio * 72)
                size = tuple(
                    max(1, round(v * ratio)) for v in (rect.width, rect.height)
                )
                im = framing.fit(
                    im, size, crop, (item.get("fitX", x), item.get("fitY", y))
                )
                radius = item.get("radius", 0) * PT * ratio
                if radius:
                    mask = Image.new("L", size)
                    ImageDraw.Draw(mask).rounded_rectangle(
                        (0, 0, size[0] - 1, size[1] - 1), radius, fill=255
                    )
                    im.putalpha(mask)
            buf = io.BytesIO()
            if im.mode == "CMYK":
                im = im.convert("RGB")
            im.save(buf, "PNG")
            pg.insert_image(rect, stream=buf.getvalue(), keep_proportion=logo)
            if item.get("border", 0) > 0:
                pg.draw_rect(rect, width=item["border"] * PT)
    doc.subset_fonts()
    return doc, round(ppi)


def manifest(spec):
    return dict(
        layout=spec,
        fonts={
            i["font"]: sha(font(i["font"]).read_bytes())
            for page in spec["pages"].values()
            for i in page["layers"]
            if i["type"] in ("field", "fixed")
        },
        presets={
            k: R.M["templates"][k]["sha256"]
            for k, v in spec["pages"].items()
            if v["asset"] == "preset"
        },
    )


def load(p, version):
    if not version:
        return None
    row = p.q("select spec from layouts where id=?", (version,)).fetchone()
    require(row and sha(row[0].encode()) == version, "Versi berubah atau hilang")
    spec = json.loads(row[0])["layout"]
    require(
        pack(manifest(spec)) == row[0], "Font atau preset berbeda dari versi tersimpan"
    )
    return spec


def assigned(p, n):
    row = p.q("select layout from assigned where n=?", (n,)).fetchone()
    return row[0] if row else None


def revision(p, k):
    row = p.q("select layout from rendered where id=?", (k,)).fetchone()
    return row[0] if row else None


def stamp(p, n, k):
    version = assigned(p, n)
    if version:
        p.q("insert into rendered values(?,?)", (k, version))


def store(p, spec):
    validate(spec)
    for key in assets(spec):
        media(p, key)
    data = pack(manifest(spec))
    version = sha(data.encode())
    p.q("insert or ignore into layouts(id,spec) values(?,?)", (version, data))
    return version


def exchange(p, path, spec=None):
    path = Path(path)
    require(path.suffix.lower() == ".zip", "Gunakan ZIP template")
    if spec:
        validate(spec)
        with zipfile.ZipFile(path, "x") as z:
            z.writestr("template.json", pack(manifest(spec)))
            for key in assets(spec):
                z.writestr(key, media(p, key))
        return path.name
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        require(
            len(names) == len(set(names)) <= 100
            and "template.json" in names
            and z.getinfo("template.json").file_size <= 90000
            and sum(f.file_size for f in z.infolist()) <= LIMIT * 3
            and not any(f.external_attr >> 28 == 10 for f in z.infolist()),
            "Isi ZIP tidak valid",
        )
        m = json.loads(z.read("template.json"))
        spec = m["layout"]
        validate(spec)
        require(
            m == manifest(spec) and set(names) == assets(spec) | {"template.json"},
            "Aset, font atau preset tidak cocok",
        )
        with p.db:
            for key in assets(spec):
                data = z.read(key)
                require(sha(data) == key, "Checksum aset salah")
                inspect(data)
                p.q("insert or ignore into media values(?,?)", (key, data))
        return spec


def crew(p, n):
    row = p.q(
        "select e.d,r.h,r.c from employee e left join revision r on e.active=r.id and e.n=r.n where e.n=?",
        (n,),
    ).fetchone()
    require(row, "Pilih kru untuk contoh")
    d, h, c = row
    return json.loads(d), p.original(h) if h else None, json.loads(c) if c else None


def preview_page(p, spec, n, k, legacy):
    d, b, c = crew(p, n)
    if b or k == "back":
        doc, ppi = render(
            p,
            spec,
            k,
            n,
            d,
            b,
            c[KINDS.index(k)] if k != "back" else None,
            True,
            legacy,
        )
    else:
        doc, ppi = base_document(p, k, spec["pages"][k])
    with doc:
        pg = doc[0]
        pix = pg.get_pixmap(
            dpi=min(180, int(1800 * 72 / max(pg.rect.width, pg.rect.height)))
        )
        return dict(
            image=base64.b64encode(pix.tobytes("png")).decode(), ppi=ppi, missing=not b
        )


def apply(p, a, legacy):
    require(
        not p.active
        and not p.watch
        and not any(not i["done"] and not i["error"] for i in p.batch),
        "Tutup sesi dan impor sebelum menerapkan",
    )
    spec = a.get("spec")
    if spec:
        validate(spec)
    people = dict(p.q("select n,active from employee"))
    scope = set(a["owners"]) if a["owners"] else set(people)
    require(scope and scope <= people.keys(), "Pilihan kru tidak valid")
    version = sha(pack(manifest(spec)).encode()) if spec else None
    targets = {n: people[n] for n in sorted(scope) if assigned(p, n) != version}
    require(targets, "Tidak ada versi yang berubah")
    token = sha(
        pack(
            [p.project_id, version, targets, [(n, assigned(p, n)) for n in targets]]
        ).encode()
    )
    if not a.get("token"):
        p.layout_token = None
        issues = []
        if spec:
            for kind in ("front", "board"):
                page = spec["pages"][kind]
                if page["asset"] != "preset" and not any(
                    item["type"] == "photo" and not item.get("hidden")
                    for item in page["layers"]
                ):
                    issues.append(kind + " · Tambahkan area foto")
        for n, k in targets.items():
            if not k:
                continue
            d, b, c = crew(p, n)
            try:
                for j, kind in enumerate(KINDS[:2]):
                    doc, ppi = render(p, spec, kind, n, d, b, c[j], True, legacy)
                    doc.close()
                    require(ppi >= 300, "Resolusi kurang dari 300 ppi")
            except (ValueError, OSError) as e:
                issues.append(d[0] + " · " + str(e))
        if spec:
            doc, back_ppi = render(
                p, spec, "back", "", [""] * 6, None, None, True, legacy
            )
            doc.close()
            if back_ppi < 300:
                issues.append("Belakang · Resolusi kurang dari 300 ppi")
        p.layout_token = token if not issues else None
        return dict(token=token, count=len(targets), issues=issues)
    require(
        a["token"] == getattr(p, "layout_token", None) == token, "Tinjau ulang cakupan"
    )
    backup = p.backup(p.root)
    with p.db:
        if spec:
            store(p, spec)
        for n, k in targets.items():
            p.q("insert or replace into assigned values(?,?)", (n, version))
            if k:
                key = uuid4().hex
                p.q(
                    "insert into revision select ?,n,d,h,c from revision where id=? and n=?",
                    (key, k, n),
                )
                stamp(p, n, key)
                autocenter.inherit(p, k, key)
                if p.q(
                    "select 1 from framing_history where id=? and previous is not null",
                    (key,),
                ).fetchone():
                    p.q(
                        "insert into framing_proposal(id,token,reason) values(?,?,?)",
                        (
                            key,
                            uuid4().hex,
                            "Template berubah, periksa ulang kedua bidang",
                        ),
                    )
                p.q("update employee set active=? where n=?", (key, n))
                p.q("insert into job(id,state) values(?,'Antre')", (key,))
            p.q(
                "insert into audit(event,n) values(?,?)",
                ("template " + (version or "2.4"), n),
            )
        p.q("update project set saved=current_timestamp")
    p.layout_token = None
    return dict(count=len(targets), backup=backup)


def command(p, op, a, legacy):
    if op == "library":
        draft = p.q("select spec from draft").fetchone()
        return dict(
            default=initial(),
            draft=json.loads(draft[0]) if draft else None,
            versions=[
                dict(id=v, name=json.loads(s)["layout"]["name"], time=t, count=c)
                for v, s, t, c in p.q(
                    "select id,spec,created,(select count(*) from assigned where layout=id) from layouts order by rowid desc"
                )
            ],
            assigned=dict(p.q("select n,layout from assigned")),
        )
    if op == "readLayout":
        return load(p, a["id"])
    if op == "importArt":
        file = Path(a["file"])
        require(file.stat().st_size <= LIMIT, "Berkas terlalu besar")
        data = file.read_bytes()
        pages = inspect(data)
        with p.db:
            p.q("insert or ignore into media values(?,?)", (sha(data), data))
        return dict(asset=sha(data), pages=pages)
    if op == "importLayout":
        return exchange(p, a["file"])
    spec = a["spec"]
    if op == "saveLayout":
        with p.db:
            if a["draft"]:
                p.q("insert or replace into draft values(1,?)", (pack(spec),))
                return "Draf"
            return store(p, spec)
    if op == "exportLayout":
        return exchange(p, a["file"], spec)
    if op == "layoutPreview":
        validate(spec)
        return preview_page(p, spec, a["uid"], a["kind"], legacy)
    if op == "applyLayout":
        return apply(p, a, legacy)
    raise ValueError("Operasi template salah")
