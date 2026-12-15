from urllib.parse import parse_qs, urlsplit

from islaparaiso.build import botones, build_site, contacto
from islaparaiso.links import bio_link, enlace, with_params


def test_los_enlaces_llevan_utm(settings):
    q = parse_qs(urlsplit(enlace(settings.brand, "venta", contenido="enlaces")).query)
    assert q["utm_source"] == ["instagram"] and q["utm_campaign"] == ["islaparaiso_venta"] and q["utm_content"] == ["enlaces"]


def test_no_se_pierden_los_parametros_que_ya_habia():
    q = parse_qs(urlsplit(with_params("https://x.es/casas?zona=inca", {"utm_source": "instagram"})).query)
    assert q == {"zona": ["inca"], "utm_source": ["instagram"]}


def test_bio(settings):
    assert bio_link(settings.public_base_url) == "https://media.example.org/"


def test_contacto_por_correo_o_por_whatsapp(settings):
    assert contacto(settings.brand, "Hola", "Asunto").startswith(f"mailto:{settings.brand['empresa']['email']}?subject=Asunto")
    settings.brand["empresa"]["whatsapp_e164"] = "+34670969427"
    assert contacto(settings.brand, "Hola, ¿qué tal?", "x") == "https://wa.me/34670969427?text=Hola%2C%20%C2%BFqu%C3%A9%20tal%3F"


def test_pagina_de_enlaces(settings, tmp_path):
    out = tmp_path / "dist"
    html = build_site(settings, out).read_text(encoding="utf-8")
    for b in botones(settings.brand):
        assert b["es"] in html and b["en"] in html
    assert "tel:+34670969427" in html and "noindex" in html and "WhatsApp" not in html
    assert (out / "assets" / "logo.svg").exists() and (out / "404.html").exists()
    assert not (out / "CNAME").exists()   # en github.io no hace falta
    settings.brand["publicacion"]["url_base"] = "https://enlaces.islaparaisoproperties.com"
    build_site(settings, out)
    assert (out / "CNAME").read_text() == "enlaces.islaparaisoproperties.com\n"
