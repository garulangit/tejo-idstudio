"""Framing CPU lokal. Hanya parameter crop yang keluar dari modul ini."""

import hashlib
import io
import math
from pathlib import Path

from PIL import Image, ImageOps

from identity import require
from renderer import render as R

ASSETS = Path(__file__).resolve().parent / "ai"
MODEL = ASSETS / "yunet.onnx"
SHA = "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"
DEFAULTS = dict(
    enabled=False,
    afterCapture=True,
    afterImport=False,
    zoom=True,
    horizontal=50,
    vertical=40,
    proportion=46,
    headroom=9,
)
RANGES = dict(
    horizontal=(35, 65), vertical=(30, 60), proportion=(25, 65), headroom=(0, 25)
)


def settings(values):
    require(
        isinstance(values, dict) and values.keys() == DEFAULTS.keys(),
        "Pengaturan Auto Center tidak lengkap",
    )
    for key, value in values.items():
        if key in RANGES:
            low, high = RANGES[key]
            require(
                type(value) is int and low <= value <= high,
                "Posisi atau proporsi tidak valid",
            )
        else:
            require(type(value) is bool, "Pilihan tidak valid")
    return values


def fit(im, size, crop, legacy_center):
    # Empat angka adalah kontrak 2.4, termasuk cara lama ImageOps.fit memperkecil.
    if len(crop) == 4:
        return ImageOps.fit(im, size, centering=legacy_center)
    require(len(crop) == 5 and crop[4] == 1, "Versi crop tidak dikenal")
    w, h = size
    x, y = round((im.width - w) * crop[1]), round((im.height - h) * crop[2])
    return im.crop((x, y, x + w, y + h))


def detect(im):
    """Validasi byte sebelum memuat DNN. Tidak membuka perangkat atau jaringan."""
    try:
        model = MODEL.read_bytes()
        require(hashlib.sha256(model).hexdigest() == SHA, "Checksum model YuNet salah")
        import cv2
        import numpy as np

        cv2.setNumThreads(1)
        small = im.copy()
        small.thumbnail((960, 960))
        w, h = small.size
        frame = cv2.cvtColor(np.asarray(small.convert("RGB")), cv2.COLOR_RGB2BGR)
        frame = cv2.copyMakeBorder(frame, 0, -h % 32, 0, -w % 32, cv2.BORDER_CONSTANT)
        net = cv2.FaceDetectorYN.create(
            "onnx",
            model,
            b"",
            frame.shape[1::-1],
            0.55,
            0.3,
            5000,
            cv2.dnn.DNN_BACKEND_OPENCV,
            cv2.dnn.DNN_TARGET_CPU,
        )
        _, faces = net.detect(frame)
    except FileNotFoundError as e:
        raise ValueError("Model YuNet tidak ditemukan") from e
    except ValueError:
        raise
    except Exception as e:
        raise ValueError("Runtime atau model YuNet gagal") from e
    if faces is None:
        return []
    faces[:, :14:2] *= im.width / w
    faces[:, 1:14:2] *= im.height / h
    return faces.tolist()


def geometry(size, field, faces, opts, old):
    """Koordinat setelah EXIF dan rotasi. x/y adalah fraksi sisa lebar/tinggi."""
    require(len(faces) > 0, "Wajah tidak ditemukan")
    require(len(faces) == 1, "Lebih dari satu wajah")
    f = faces[0]
    require(
        len(f) == 15 and all(map(math.isfinite, f)) and f[-1] >= 0.80,
        "Keyakinan deteksi rendah",
    )
    x, y, w, h, ex, ey, ex2, ey2, *_ = f
    W, H = size
    require(
        min(w, h) >= 40
        and min(ex, ex2) >= x
        and max(ex, ex2) <= x + w
        and 0.2 * w <= abs(ex2 - ex) <= 0.85 * w
        and abs(ey2 - ey) <= 0.28 * h
        and y < min(ey, ey2) <= max(ey, ey2) < y + h,
        "Landmark atau ukuran wajah kurang jelas",
    )
    fw, fh = field
    scale = min(W / fw, H / fh)
    # Titik tengah mata menstabilkan posisi X. Ruang kepala dihitung di atas
    # kotak deteksi, bukan di atas batas rambut yang tidak diukur YuNet.
    z = (
        max(1, min(5, scale * fh * opts["proportion"] / 100 / h))
        if opts["zoom"]
        else old[0]
    )
    require(
        1 <= z <= 5 and scale / z * 72 >= 300, "Resolusi efektif kurang dari 300 ppi"
    )
    cw, ch = round(fw * scale / z), round(fh * scale / z)
    left = min(W - cw, max(0, (ex + ex2) / 2 - cw * opts["horizontal"] / 100))
    top = min(
        H - ch,
        max(
            0,
            min(
                y + h / 2 - ch * opts["vertical"] / 100, y - ch * opts["headroom"] / 100
            ),
        ),
    )
    require(
        left + 0.025 * cw <= x
        and x + w <= left + 0.975 * cw
        and y - top + 1 >= opts["headroom"] / 100 * ch
        and y + h <= top + 0.965 * ch
        and h / ch >= 0.15,
        "Ruang wajah atau batas foto tidak memadai",
    )
    return [z, left / max(1, W - cw), top / max(1, H - ch), old[3], 1]


def field_for(spec, kind):
    page = spec["pages"][kind] if spec else None
    boxes = []
    if not page or page["asset"] == "preset":
        boxes.append((*R.M["templates"][kind]["photo"]["inner"][2:], 0))
    if page:
        boxes.extend(
            (layer["w"] * 72 / 25.4, layer["h"] * 72 / 25.4, layer.get("rotation", 0))
            for layer in page["layers"]
            if layer["type"] == "photo" and not layer.get("hidden")
        )
    require(boxes, "Template tidak memiliki bidang foto")
    w, h, r = boxes[0]
    require(
        all(
            math.isclose(w / h, a / b, rel_tol=0.001) and r == angle
            for a, b, angle in boxes
        ),
        "Rasio atau rotasi antarbidang berbeda, gunakan crop manual",
    )
    return max(boxes, key=lambda item: item[1])


def propose(data, old, opts, spec=None):
    settings(opts)
    require(opts["enabled"], "Aktifkan Auto Center di Pengaturan")
    with Image.open(io.BytesIO(data), formats=["JPEG", "PNG"]) as raw:
        require(raw.width * raw.height <= 50000000, "Foto melebihi batas")
        source = ImageOps.exif_transpose(raw)
    cache = {}
    crops = []
    for index, kind in enumerate(("front", "board")):
        w, h, rotation = field_for(spec, kind)
        angle = (old[index][3] + rotation) % 360
        if angle not in cache:
            im = source.rotate(-angle, expand=True) if angle else source
            cache[angle] = (im.size, detect(im))
        size, faces = cache[angle]
        crops.append(geometry(size, (w, h), faces, opts, old[index]))
    return crops


def safe_proposal(data, old, opts, spec):
    try:
        return propose(data, old, opts, spec), ""
    except ValueError as err:
        return old, str(err)
    except Exception:
        return old, "Foto gagal dianalisis, gunakan crop manual"


def smoke():
    data = (ASSETS / "astronaut.png").read_bytes()
    require(
        hashlib.sha256(data).hexdigest()
        == "88431cd9653ccd539741b555fb0a46b61558b301d4110412b5bc28b5e3ea6cb5",
        "Sampel uji berubah",
    )
    with Image.open(io.BytesIO(data)) as raw:
        faces = detect(raw)
    require(
        len(faces) == 1 and faces[0][-1] > 0.85 and 160 < faces[0][0] < 195,
        "Inferensi YuNet gagal",
    )
    import cv2
    import numpy

    return dict(
        faces=1,
        score=faces[0][-1],
        model=SHA,
        opencv=cv2.__version__,
        numpy=numpy.__version__,
    )
