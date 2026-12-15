import pytest
from PIL import Image

from islaparaiso.content import load_posts
from islaparaiso.render import backgrounds_for, reading_seconds, rich

playwright = pytest.importorskip("playwright")


def test_formato_de_texto():
    assert str(rich("Hola *mundo* y **más** <b>")) == "Hola <em>mundo</em> y <strong>más</strong> &lt;b&gt;"
    assert "8\u00a0%" in rich("8 % de impuesto")
    assert str(rich("That's the one")) == "That’s the one"


def test_no_hay_dos_fondos_claros_iguales_seguidos(settings):
    for p in load_posts(settings.content_file):
        fondos = backgrounds_for(p)
        for i, (a, b) in enumerate(zip(fondos, fondos[1:]), 1):
            if not p.slides[i].background:
                assert a != b or a in ("color", "pizarra"), p.id


def test_los_videos_duran_lo_que_se_tarda_en_leerlos(settings):
    for p in load_posts(settings.content_file):
        if p.formato == "reel":
            assert 6 <= sum(reading_seconds(s) for s in p.slides) <= 32, p.id


@pytest.mark.slow
def test_todas_las_estaticas_caben(settings, tmp_path):
    from islaparaiso.build import build_media

    ids = [p.id for p in load_posts(settings.content_file) if p.formato != "reel"]
    res = build_media(settings, tmp_path / "dist", only=ids)
    assert res["posts"] == len(ids) and res["warnings"] == []
    img = Image.open(tmp_path / "dist" / "media" / "hola-isla-paraiso" / "01.jpg")
    assert img.size == (1080, 1350) and img.format == "JPEG"
