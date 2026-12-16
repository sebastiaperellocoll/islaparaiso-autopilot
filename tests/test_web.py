"""La web: contenidos válidos, direcciones, enlaces internos, idiomas y visibilidad en Google."""
import json
import re
from datetime import date
from pathlib import Path

import pytest

from islaparaiso.articulos import cargar_articulo, cargar_articulos, publicados, validar_articulos
from islaparaiso.build import build_site
from islaparaiso.web import Web, dinero, fecha_larga, itp, numero, porcentaje, validar

IDIOMAS = ("es", "en", "de", "ca")
HOY = date(2026, 12, 20)


@pytest.fixture(scope="module")
def sitio(tmp_path_factory):
    from islaparaiso.config import load_settings

    s = load_settings(env={"PUBLIC_BASE_URL": "https://www.islaparaisoproperties.com"})
    out = tmp_path_factory.mktemp("web")
    build_site(s, out, today=HOY)
    return out


def paginas(out: Path) -> dict[str, str]:
    return {"/" + str(p.relative_to(out).parent).replace(".", "", 1).strip("/") + ("/" if p.parent != out else ""): p.read_text(encoding="utf-8")
            for p in out.rglob("index.html") if "enlaces" not in p.parts}


def test_el_contenido_es_valido(settings):
    assert validar(settings) == []


def test_el_impuesto_de_compra_va_por_tramos(settings):
    tramos = Web(settings).fiscal["itp"]["tramos"]
    assert [round(itp(v, tramos)) for v in (300_000, 400_000, 500_000, 750_000, 1_180_000, 2_500_000)] == [24_000, 32_000, 41_000, 65_000, 111_600, 275_000]


def test_cifras_y_fechas_en_cada_idioma(settings):
    assert numero(1234567.5, "es", 1) == "1.234.567,5" and numero(1234567.5, "en", 1) == "1,234,567.5"
    assert dinero(1180000, "en") == "€1,180,000" and dinero(1180000, "de") == "1.180.000\u00a0€"
    assert porcentaje(-3.7, "es", True) == "−3,7\u00a0%" and porcentaje(8, "en") == "8%"
    meses = Web(settings).textos["meses"]
    assert fecha_larga(date(2026, 4, 1), "ca", meses) == "1 d’abril de 2026"
    assert fecha_larga(date(2026, 12, 16), "de", meses) == "16. Dezember 2026"


def test_todas_las_paginas_existen_en_los_cuatro_idiomas(settings):
    w = Web(settings)
    for clave in list(w.paginas) + [f"zona:{z}" for z in w.zonas] + [f"casa:{c['clave']}" for c in w.casas]:
        assert set(w.alternos(clave)) == set(IDIOMAS), clave


def test_las_direcciones_de_la_web_anterior_siguen_funcionando(sitio):
    for d in ("propiedades-venta", "propiedades-alquiler", "contacto", "noticias", "quienes-somos", "aviso-legal", "politica-de-privacidad"):
        assert (sitio / d / "index.html").exists(), d


def test_enlaces_internos_y_recursos(sitio):
    for ruta, html in paginas(sitio).items():
        assert html.count("<h1") == 1, ruta
        assert not re.search(r"\{(precio|alquiler|titular|nif|domicilio)", html), ruta
        for u in re.findall(r'(?:href|src)="(/[^"]*)"', html):
            f = sitio / u.split("#")[0].split("?")[0].lstrip("/")
            assert (f / "index.html" if u.split("#")[0].endswith("/") else f).exists(), f"{ruta} → {u}"
        for bloque in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
            assert json.loads(bloque)["@graph"][0]["@type"] == "RealEstateAgent"


def test_los_bloques_no_van_dentro_de_un_span(sitio):
    """HTML válido: un titular, un párrafo o una lista dentro de <span> o de <p> es un error para el validador del W3C."""
    from html.parser import HTMLParser

    bloques = {"h1", "h2", "h3", "h4", "p", "div", "ul", "ol", "section", "article", "table", "details", "form"}

    class Mirar(HTMLParser):
        def __init__(self):
            super().__init__()
            self.abiertas, self.mal = [], []

        def handle_starttag(self, tag, attrs):
            if tag in bloques and {"span", "p"} & set(self.abiertas):
                self.mal.append((tag, self.getpos()))
            if tag in bloques | {"span", "a", "svg"}:
                self.abiertas.append(tag)

        def handle_endtag(self, tag):
            if tag in self.abiertas:
                del self.abiertas[len(self.abiertas) - 1 - self.abiertas[::-1].index(tag):]

    for ruta, html in paginas(sitio).items():
        m = Mirar()
        m.feed(html)
        assert not m.mal, (ruta, m.mal[:3])


def test_la_pagina_solo_ejecuta_su_propio_codigo(sitio):
    from html import unescape

    from islaparaiso.web import politica

    for ruta, html in {**paginas(sitio), "404": (sitio / "404.html").read_text(encoding="utf-8")}.items():
        csp = unescape(re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', html).group(1))
        codigo = re.findall(r"<script>(.*?)</script>", html, re.S)
        assert len(codigo) == 1 and csp == politica(codigo[0]), ruta
        assert not re.search(r"\son[a-z]+=", re.sub(r"<script.*?</script>", "", html, flags=re.S)), ruta   # nada de onclick=…
        assert not re.search(r'<(?:script|iframe|img)[^>]+src="https?:', html), ruta                        # nada cargado de fuera
    assert "Content-Security-Policy" in (sitio / "enlaces" / "index.html").read_text(encoding="utf-8")


def test_cada_version_apunta_a_las_demas(sitio):
    html = paginas(sitio)
    alt = {r: dict(re.findall(r'<link rel="alternate" hreflang="([a-z-]+)" href="https://www.islaparaisoproperties.com([^"]+)"', h)) for r, h in html.items()}
    for ruta, d in alt.items():
        for idioma, otra in d.items():
            if idioma != "x-default":
                assert {k: v for k, v in alt[otra].items()} == d, f"{ruta} ↔ {otra}"


def test_con_el_dominio_propio_se_ve_en_google_y_en_pruebas_no(sitio, settings, tmp_path):
    portada = (sitio / "index.html").read_text()
    assert "index, follow" in portada and 'rel="canonical" href="https://www.islaparaisoproperties.com/"' in portada
    mapa = (sitio / "sitemap.xml").read_text()
    assert "Sitemap: https://www.islaparaisoproperties.com/sitemap.xml" in (sitio / "robots.txt").read_text()
    assert mapa.count("<url>") == len(paginas(sitio)) and "/enlaces/" not in mapa
    settings.env["PUBLIC_BASE_URL"] = "https://alguien.github.io/repo"
    build_site(settings, tmp_path, today=HOY)
    prueba = (tmp_path / "index.html").read_text()
    assert "noindex" in prueba and 'href="/repo/vender-casa-mallorca/"' in prueba and "Sitemap" not in (tmp_path / "robots.txt").read_text()


def test_verificacion_de_google_con_archivo_o_con_etiqueta(sitio, settings, tmp_path):
    archivo = settings.brand["publicacion"]["google_verificacion"]
    assert (sitio / archivo).read_text(encoding="utf-8") == f"google-site-verification: {archivo}"
    assert archivo not in (sitio / "sitemap.xml").read_text(encoding="utf-8")
    assert "google-site-verification" not in (sitio / "index.html").read_text(encoding="utf-8")
    settings.brand["publicacion"]["google_verificacion"] = "AbC-123_xyz"
    build_site(settings, tmp_path / "web", today=HOY)
    assert '<meta name="google-site-verification" content="AbC-123_xyz">' in (tmp_path / "web" / "index.html").read_text(encoding="utf-8")
    assert not list((tmp_path / "web").glob("google*.html"))


def test_los_articulos_con_fecha_futura_esperan(settings):
    arts = cargar_articulos(settings.root / "content" / "articulos")
    antes, despues = publicados(arts, "es", date(2026, 12, 16)), publicados(arts, "es", date(2026, 12, 31))
    assert 0 < len(antes) < len(despues)
    assert [a.fecha for a in despues] == sorted((a.fecha for a in despues), reverse=True)


def test_el_validador_avisa_de_los_errores(tmp_path):
    f = tmp_path / "es" / "2026-12-20-prueba.md"
    f.parent.mkdir()
    f.write_text("---\ntitulo: Prueba\ncategoria: otra\ndescripcion: corta\nfuentes: [{nombre: x, url: http://x.es}]\n---\nTexto.\n", encoding="utf-8")
    e = " ".join(validar_articulos([cargar_articulo(f)]))
    for aviso in ("categoría", "descripción", "esencial", "https", "corto"):
        assert aviso in e


def test_aviso_a_los_buscadores(sitio, tmp_path):
    from islaparaiso import buscadores

    enviados = []

    class Respuesta:
        status_code = 202

    def enviar(url, json, timeout):
        enviados.append(json)
        return Respuesta()

    origen = "https://www.islaparaisoproperties.com"
    assert "202" in buscadores.avisar(sitio, origen, date(2026, 12, 18), enviar=enviar, comprobar=lambda o: True)
    assert enviados[0]["host"] == "www.islaparaisoproperties.com" and (sitio / f"{enviados[0]['key']}.txt").exists()
    assert any("/noticias/euribor" in u for u in enviados[0]["urlList"])
    for carpeta, en_linea in ((tmp_path, True), (sitio, False)):   # sin la clave, o con el dominio aún en la web de antes
        assert "aún no está en su dominio" in buscadores.avisar(carpeta, origen, HOY, enviar=enviar, comprobar=lambda o: en_linea)
    assert len(enviados) == 1
