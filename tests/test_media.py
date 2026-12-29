import cv2
import pytest
from PIL import Image

from app.design import DEFAULT, crop_image, rr, suggest
from tools.simulate import chart


def test_faces(monkeypatch):
    class Face:
        def detectMultiScale(self, *args, **kwargs):
            return [(50, 90, 180, 180), (300, 120, 120, 120)]

    monkeypatch.setattr(cv2, "CascadeClassifier", lambda path: Face())
    assert any("2 wajah" in msg for msg in suggest(chart(1))["warn"])


def test_crop(tmp_path):
    spec = rr.M["templates"]["board"]["photo"]
    with pytest.raises(ValueError):
        crop_image(chart(2), dict(DEFAULT, x=2), spec)
    img, ppi = crop_image(chart(2), dict(DEFAULT, zoom=2, rotation=90, white=True), spec)
    assert 0 < ppi < 300 and Image.open(img).getpixel((0, 0)) == (255, 255, 255)
    # Alpha compositing is handled by the renderer on local transparent PNGs.
    path = tmp_path / "rgba.png"
    Image.new("RGBA", (600, 900), (90, 0, 100, 0)).save(path)
    with rr.render(
        "front", {"name": "TEST", "position": "STAF", "nik": "000023"}, path, preview=True
    ) as doc:
        pix = doc[0].get_pixmap()
        assert pix.pixel(110, 180) == (255, 255, 255)


def test_master_hash(tmp_path):
    bad = tmp_path / "changed.pdf"
    bad.write_bytes(b"bad")
    with pytest.raises(ValueError):
        rr.source(dict(rr.M["templates"]["front"], path=str(bad)))


def test_assets(monkeypatch):
    from app.assets import HASHES, verify_assets

    verify_assets()
    monkeypatch.setitem(HASHES, "mapping.json", "0" * 64)
    with pytest.raises(ValueError):
        verify_assets()
