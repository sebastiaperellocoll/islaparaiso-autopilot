from datetime import date

from islaparaiso.clips import load_clips
from islaparaiso.config import load_yaml
from islaparaiso.content import THEMES, load_posts, post_from_dict, validate_posts, window_contains


def test_la_cola_real_es_valida(settings):
    posts = load_posts(settings.content_file)
    assert len(posts) >= 50
    assert validate_posts(posts, load_yaml(settings.hashtags_file), clips=load_clips(settings), dibujos=settings.dibujos()) == []
    assert set(settings.brand["temas"]) == set(THEMES)


def test_ningun_tema_se_come_la_cola(settings):
    posts = load_posts(settings.content_file)
    for t in THEMES:
        assert sum(p.tema == t for p in posts) <= len(posts) / 3, t


def test_ventanas_con_fecha_completa():
    assert window_contains("2026-12-26", "2027-01-25", date(2027, 1, 2))
    assert not window_contains("2026-12-26", "2027-01-25", date(2027, 1, 26))
    assert not window_contains("2026-12-26", None, date(2026, 12, 25))


def test_ventanas_anuales_y_fin_de_ano():
    assert window_contains("02-08", "02-14", date(2031, 2, 10))
    assert not window_contains("02-08", "02-14", date(2031, 2, 15))
    assert window_contains("12-27", "01-08", date(2027, 1, 3))
    assert window_contains("12-27", "01-08", date(2026, 12, 30))
    assert not window_contains("12-27", "01-08", date(2027, 1, 9))


def test_la_validacion_avisa_de_los_errores():
    mala = post_from_dict({"id": "X mal", "tema": "coches", "formato": "carrusel",
                           "diapositivas": [{"plantilla": "dato", "dibujo": "ovni"}], "texto": {"gancho": ""}})
    reel = post_from_dict({"id": "reel-sin-video", "tema": "vender", "formato": "reel",
                           "diapositivas": [{"plantilla": "portada", "titulo": "A"}, {"plantilla": "cta", "titulo": "B"}],
                           "texto": {"gancho": "Hola", "en": "Hi"}})
    errores = " | ".join(validate_posts([mala, reel], {}, clips={}, dibujos={"casa"}))
    for trozo in ("id no válido", "tema 'coches'", "entre 2 y 10", "gancho", "cifra", "texto.en", "«ovni»", "necesita «clip»"):
        assert trozo in errores, trozo
