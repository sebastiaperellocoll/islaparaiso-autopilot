import shutil
import subprocess

import pytest
from PIL import Image, ImageStat

import islaparaiso.clips as clips_mod
from islaparaiso.clips import Clip, aligerar, available, buscar_archivo, download_clip, load_clips, used_clip_ids, validate_clips
from islaparaiso.content import load_posts

ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="hace falta ffmpeg")


def _fake_clip(path, size="720x1280", seconds=6):
    """Vídeo sintético (barras de prueba en movimiento) para no depender de internet."""
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                    "-i", f"testsrc2=size={size}:rate=25", "-t", str(seconds), "-pix_fmt", "yuv420p", str(path)], check=True)
    return path


def _settings_with_clips(project, clips_dir):
    from islaparaiso.config import load_settings

    return load_settings(project, env={"PUBLIC_BASE_URL": "https://media.example.org", "ISLAPARAISO_CLIPS_DIR": str(clips_dir)})


def test_catalogo_valido_y_con_origen(settings):
    catalog = load_clips(settings)
    assert catalog and validate_clips(catalog) == []
    posts = load_posts(settings.content_file)
    assert all(c in catalog for c in used_clip_ids(posts))
    for c in catalog.values():
        assert c.pexels and c.pagina.startswith("https://www.pexels.com/video/") and c.descripcion, c.id


def test_cada_reel_estrena_portada(settings):
    portadas = [p.slides[0].data["clip"] for p in load_posts(settings.content_file) if p.formato == "reel"]
    assert len(portadas) == len(set(portadas))


def test_busca_el_archivo_por_el_numero(monkeypatch):
    probadas = []

    def existe(url):
        probadas.append(url)
        return url.endswith("-uhd_1440_2560_30fps.mp4")

    monkeypatch.setattr(clips_mod, "_existe", existe)
    assert buscar_archivo(123) == "https://videos.pexels.com/video-files/123/123-uhd_1440_2560_30fps.mp4"
    assert buscar_archivo(39_000_000) is None and len(probadas) < 12


@ffmpeg
def test_descarga_valida_el_video_y_no_repite(project, tmp_path, monkeypatch):
    settings = _settings_with_clips(project, tmp_path / "clips")
    clip = load_clips(settings)["llaves-casa"]   # tiene «archivo» directo
    data = _fake_clip(tmp_path / "origen.mp4").read_bytes()
    llamadas = []
    monkeypatch.setattr(clips_mod, "_get", lambda url, headers=None, timeout=120: llamadas.append(url) or data)
    ok, msg = download_clip(settings, clip)
    assert ok and "descargado" in msg and llamadas == [clip.archivo] and available(settings, clip)
    assert download_clip(settings, clip) == (True, "ya estaba") and len(llamadas) == 1

    # Si lo que llega no es un vídeo (p. ej. una página de error), no se guarda
    otro = load_clips(settings)["tranvia-soller"]
    monkeypatch.setattr(clips_mod, "_existe", lambda url: False)
    monkeypatch.setattr(clips_mod, "_get", lambda url, headers=None, timeout=120: b"<html>403</html>" * 2000)
    ok, msg = download_clip(settings, otro)
    assert not ok and "pexels" in msg and not available(settings, otro)


@ffmpeg
def test_los_clips_pesados_se_aligeran(tmp_path):
    origen = _fake_clip(tmp_path / "grande.mp4", "1440x2560", 4)
    aligerar(origen, tmp_path / "ok.mp4", Clip(id="x", inicio=1), max_mb=0.01, segundos=1.5)
    info = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height:format=duration", "-of", "default=nw=1",
                           str(tmp_path / "ok.mp4")], capture_output=True, text=True).stdout
    assert "width=1080" in info and "height=1920" in info and 2.3 < float(info.split("duration=")[1].split()[0]) < 2.8


@ffmpeg
def test_la_huella_cambia_cuando_llega_el_clip_pero_no_con_el_texto(project, tmp_path):
    from islaparaiso.build import _digest

    settings = _settings_with_clips(project, tmp_path / "clips")
    post = next(p for p in load_posts(settings.content_file) if p.id == "reel-soller")
    antes = _digest(post, settings)
    post.raw["texto"]["cuerpo"] = "Otro texto"
    assert _digest(post, settings) == antes
    settings.brand["empresa"]["email"] = "otro@example.org"      # no sale en las imágenes
    assert _digest(post, settings) == antes
    settings.brand["empresa"]["telefono"] = "600 00 00 00"       # este sí
    assert _digest(post, settings) != antes
    settings.brand["empresa"]["telefono"] = "670 96 94 27"
    assert _digest(post, settings) == antes
    _fake_clip(tmp_path / "clips" / load_clips(settings)[post.slides[0].data["clip"]].filename)
    assert _digest(post, settings) != antes


@ffmpeg
@pytest.mark.slow
def test_reel_con_video_real_de_fondo(project, tmp_path):
    pytest.importorskip("playwright")
    from islaparaiso.build import build_media

    settings = _settings_with_clips(project, tmp_path / "clips")
    catalog = load_clips(settings)
    post = next(p for p in load_posts(settings.content_file) if p.id == "reel-tres-errores-vender")
    ids = [s.data["clip"] for s in post.slides if s.data.get("clip")]
    for i, cid in enumerate(ids):   # uno horizontal, para probar el recorte a 9:16
        _fake_clip(tmp_path / "clips" / catalog[cid].filename, size="1280x720" if i == 1 else "720x1280")
    res = build_media(settings, tmp_path / "dist", only=[post.id], make_video=True)
    assert res["warnings"] == [] and res["notes"] == []
    out = tmp_path / "dist" / "media" / post.id
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height:format=duration",
                            "-of", "default=nw=1", str(out / "reel.mp4")], capture_output=True, text=True).stdout
    assert "width=1080" in probe and "height=1920" in probe
    assert 12 < float(probe.split("duration=")[1].split()[0]) < 30
    portada = Image.open(out / "cover.jpg")
    assert portada.size == (1080, 1920)
    assert ImageStat.Stat(portada.convert("L").crop((0, 500, 1080, 900))).stddev[0] > 20   # hay vídeo debajo

    # Sin el clip, la diapositiva sale con el fondo de marca y queda anotado
    (tmp_path / "clips" / catalog[ids[0]].filename).unlink()
    res = build_media(settings, tmp_path / "dist2", only=[post.id], make_video=False)
    assert any(ids[0] in n for n in res["notes"]) and res["warnings"] == []
