import re

from islaparaiso.captions import build_caption, caption_problems, pie_imagen
from islaparaiso.config import load_yaml
from islaparaiso.content import load_posts


def test_todos_los_textos_caben_y_van_en_dos_idiomas(settings):
    tags = load_yaml(settings.hashtags_file)
    for p in load_posts(settings.content_file):
        cap = build_caption(p, settings.brand, tags)
        assert caption_problems(cap) == [], p.id
        assert cap.startswith(p.gancho)
        assert "enlace en la bio" in cap and "link in bio" in cap
        assert cap.index("🇬🇧 " + p.ingles[:20].replace("'", "’")) > cap.index(p.cuerpo[:20]), p.id
        assert not re.search(r"\w'\w", cap), p.id   # apóstrofos tipográficos en el inglés
        assert "Isla Paraíso Properties, agencia inmobiliaria" in cap
        n_tags = len(re.findall(r"(?<!\w)#\w+", cap))
        assert 1 <= n_tags <= settings.brand["instagram"]["max_hashtags"]


def test_las_fuentes_salen_en_el_texto(settings):
    tags = load_yaml(settings.hashtags_file)
    post = next(p for p in load_posts(settings.content_file) if p.id == "compradores-extranjeros-37")
    assert "Fuentes / Sources: Colegio de Registradores" in build_caption(post, settings.brand, tags)


def test_el_numero_de_registro_sale_solo_si_lo_hay(settings):
    tags = load_yaml(settings.hashtags_file)
    post = load_posts(settings.content_file)[0]
    settings.brand["empresa"]["registro_agentes"] = ""
    assert "Reg. agentes" not in pie_imagen(settings.brand)
    settings.brand["empresa"]["registro_agentes"] = "123"
    assert pie_imagen(settings.brand).endswith("Reg. agentes n.º 123")
    assert "agentes inmobiliarios de las Illes Balears n.º 123" in build_caption(post, settings.brand, tags)


def test_la_biografia_cabe(settings):
    assert len(settings.brand["marca"]["bio_instagram"]) <= 150
