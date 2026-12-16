"""Web de Isla Paraíso en cuatro idiomas: páginas de servicios, zonas, casas, precios, calculadora y noticias.

Todo sale de archivos de texto:
  content/web/paginas/*.yaml   una página por archivo, con sus cuatro idiomas
  content/web/zonas/*.yaml     una zona de Baleares por archivo
  content/web/textos.yaml      menús, botones y formularios
  content/web/precios.yaml     precio por municipio
  content/propiedades/*.yaml   casas en venta o alquiler
  content/articulos/<idioma>/  noticias y guías (ver articulos.py)

Mientras la dirección de config/brand.yaml sea de github.io, la web sale con «noindex» (es una vista previa).
Con el dominio propio se vuelve visible para Google y se genera el archivo CNAME.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import shutil
import tempfile
from dataclasses import dataclass, field
from datetime import date
from email.utils import format_datetime
from datetime import datetime, time, timezone
from html import escape
from pathlib import Path
from urllib.parse import quote, urlsplit
from xml.sax.saxutils import escape as xml

import markdown
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup

from . import buscadores
from .articulos import IDIOMAS, Articulo, cargar_articulos, hoy_mallorca, publicados, validar_articulos
from .config import Settings, load_yaml
from .render import rich

LOCAL = {"es": "es_ES", "en": "en_GB", "de": "de_DE", "ca": "ca_ES"}
NAV = ("vender", "comprar", "alquilar", "venta", "zonas", "noticias", "contacto")
TEMA_CATEGORIA = {"mercado": "comprar", "normativa": "marca", "fiscalidad": "mallorca", "vender": "vender",
                  "comprar": "comprar", "alquilar": "alquilar", "extranjeros": "extranjeros", "mallorca": "mallorca"}
DIBUJO_CATEGORIA = {"mercado": "lupa", "normativa": "papeles", "fiscalidad": "monedas", "vender": "cartel",
                    "comprar": "llave", "alquilar": "ventana", "extranjeros": "maleta", "mallorca": "pueblo"}
CARTEL = {"en": ("FOR", "SALE", 40), "de": ("ZU", "VERKAUFEN", 26), "ca": ("EN", "VENDA", 40)}   # el letrero del dibujo «cartel»
_ENLACE = re.compile(r"\]\((pag|zona|art|casa):([a-z0-9-]+)(#[^)]*)?\)")
_DATO = re.compile(r"\{(precio|alquiler):([^}]+)\}")   # {precio:Inca}, {alquiler:baleares}: cifras de precios.yaml


def politica(js: str) -> str:
    """Lo único que el navegador deja hacer a la página: sus estilos, fotos y letras, y este código exacto (por su huella).

    Si alguien consiguiera colar otro script, otra imagen o un formulario que mande datos fuera, el navegador lo bloquea.
    """
    huella = base64.b64encode(hashlib.sha256(js.encode("utf-8")).digest()).decode("ascii")
    return (f"default-src 'none'; script-src 'sha256-{huella}'; style-src 'unsafe-inline'; img-src 'self' data:; font-src 'self'; "
            "connect-src 'none'; form-action 'none'; base-uri 'none'")


class Falta(StrictUndefined):
    """Un campo que no está en el YAML vale como «no» en un {% if %}, pero da error si se intenta escribir."""

    def __bool__(self) -> bool:
        return False


@dataclass
class Pagina:
    clave: str
    idioma: str
    ruta: str
    plantilla: str
    titulo: str
    descripcion: str
    h1: str
    datos: dict = field(default_factory=dict)
    tema: str = "marca"
    dibujo: str = "pueblo"
    modificado: date | None = None
    migas: list[tuple[str, str]] = field(default_factory=list)   # (texto, ruta)
    imagen: str | None = None                                    # para compartir; si no, se genera
    tipo_og: str = "website"
    en_sitemap: bool = True


def tipografia(x):
    """Apóstrofo tipográfico (l’illa, it’s) en todos los textos cargados, menos en las direcciones."""
    if isinstance(x, dict):
        return {k: tipografia(v) for k, v in x.items()}
    if isinstance(x, list):
        return [tipografia(v) for v in x]
    return re.sub(r"(?<=\w)'(?=\w)", "’", x) if isinstance(x, str) and not x.startswith("http") else x


def sin_marcas(texto: str) -> str:
    return re.sub(r"\*+", "", str(texto or "")).strip()


# ── Formatos por idioma ───────────────────────────────────────
def numero(n: float, idioma: str, dec: int = 0) -> str:
    s = f"{n:,.{dec}f}"
    return s if idioma == "en" else s.replace(",", "·").replace(".", ",").replace("·", ".")


def dinero(n: float, idioma: str) -> str:
    return f"€{numero(n, 'en')}" if idioma == "en" else f"{numero(n, idioma)}\u00a0€"


def porcentaje(n: float, idioma: str, signo: bool = False) -> str:
    dec = 0 if float(n).is_integer() and not signo else 1
    s = numero(abs(n), idioma, dec)
    pre = ("+" if n > 0 else "−" if n < 0 else "") if signo else ("−" if n < 0 else "")
    return f"{pre}{s}%" if idioma == "en" else f"{pre}{s}\u00a0%"


def fecha_larga(d: date, idioma: str, meses: dict) -> str:
    mes = meses[idioma][d.month - 1]
    if idioma == "en":
        return f"{d.day} {mes} {d.year}"
    if idioma == "de":
        return f"{d.day}. {mes} {d.year}"
    if idioma == "ca":
        return f"{d.day} {'d’' if mes[0] in 'ao' else 'de '}{mes} de {d.year}"
    return f"{d.day} de {mes} de {d.year}"


def itp(valor: float, tramos: list[list[float]]) -> float:
    """Impuesto de transmisiones (tarifa general). tramos: [[hasta, tipo %], …], el último sin límite (null)."""
    total, desde = 0.0, 0.0
    for hasta, tipo in tramos:
        tope = valor if hasta is None else min(valor, hasta)
        if tope > desde:
            total += (tope - desde) * tipo / 100
        if hasta is None or valor <= hasta:
            break
        desde = hasta
    return total


class Web:
    def __init__(self, settings: Settings, hoy: date | None = None):
        self.s, self.hoy = settings, hoy or hoy_mallorca()
        self.marca = settings.brand
        self.empresa = self.marca.get("empresa", {})
        # Search Console deja verificar con un archivo (googleXXXX.html) o con una etiqueta: según lo que se ponga
        # en brand.yaml, sale uno u otra.
        codigo = str((self.marca.get("publicacion") or {}).get("google_verificacion") or "").strip()
        self.google_archivo = codigo if re.fullmatch(r"google[0-9a-f]+\.html", codigo) else ""
        self.google = "" if self.google_archivo else codigo
        base = settings.public_base_url.rstrip("/")
        self.origen, self.base = base, urlsplit(base).path.rstrip("/")
        host = urlsplit(base).hostname or ""
        self.indexable = bool(host) and not host.endswith(("github.io", "localhost", "example.org"))
        c = settings.root / "content"
        self.textos = tipografia(load_yaml(c / "web" / "textos.yaml"))
        self.precios = load_yaml(c / "web" / "precios.yaml")
        self.fiscal = load_yaml(c / "web" / "impuestos.yaml")
        self.fotos = load_yaml(c / "web" / "fotos.yaml")
        self.paginas = {d["clave"]: d for d in (tipografia(load_yaml(p)) for p in sorted((c / "web" / "paginas").glob("*.yaml")))}
        self.zonas = {d["clave"]: d for d in sorted((tipografia(load_yaml(p)) for p in (c / "web" / "zonas").glob("*.yaml")),
                                                    key=lambda d: d.get("orden", 99))}
        self.casas = [d for d in (tipografia(load_yaml(p)) for p in sorted((c / "propiedades").glob("*.yaml"))) if not d.get("borrador")]
        self.articulos = cargar_articulos(c / "articulos")
        for a in self.articulos:
            a.titulo, a.descripcion, a.esencial, a.fuentes = tipografia([a.titulo, a.descripcion, a.esencial, a.fuentes])
        self.vivos = publicados(self.articulos, hoy=self.hoy)
        self.dibujos = {p.stem: p.read_text(encoding="utf-8") for p in settings.dibujos_dir.glob("*.svg")}
        self.rutas: dict[tuple[str, str], str] = {}
        self._mapa()
        self.env = Environment(loader=FileSystemLoader(str(settings.site_dir / "web")), autoescape=True,
                               undefined=Falta, trim_blocks=True, lstrip_blocks=True)
        self.env.filters["rich"] = rich

    # ── Direcciones ───────────────────────────────────────────
    def pre(self, i: str) -> str:
        return "/" if i == "es" else f"/{i}/"

    def slug(self, clave: str, i: str) -> str:
        return self.paginas[clave][i]["slug"]

    def _mapa(self) -> None:
        for i in IDIOMAS:
            for clave, d in self.paginas.items():
                if i in d:
                    self.rutas[(clave, i)] = self.pre(i) + (f"{d[i]['slug']}/" if d[i].get("slug") else "")
            for clave, z in self.zonas.items():
                if i in z:
                    self.rutas[(f"zona:{clave}", i)] = f"{self.pre(i)}{self.slug('zonas', i)}/{z[i]['slug']}/"
            for c in self.casas:
                if i in c:
                    lista = "venta" if c["operacion"] == "venta" else "alquiler"
                    self.rutas[(f"casa:{c['clave']}", i)] = f"{self.pre(i)}{self.slug(lista, i)}/{c[i]['slug']}/"
        for a in self.vivos:
            self.rutas[(a.clave, a.idioma)] = f"{self.pre(a.idioma)}{self.slug('noticias', a.idioma)}/{a.slug}/"

    def ruta(self, clave: str, i: str) -> str:
        """Dirección en ese idioma; si no existe, la de castellano."""
        r = self.rutas.get((clave, i)) or self.rutas.get((clave, "es"))
        if not r:
            raise KeyError(f"no existe la página «{clave}»")
        return r

    def href(self, clave: str, i: str) -> str:
        return self.base + self.ruta(clave, i)

    def alternos(self, clave: str) -> dict[str, str]:
        return {i: self.rutas[(clave, i)] for i in IDIOMAS if (clave, i) in self.rutas}

    # ── Textos ────────────────────────────────────────────────
    def t(self, i: str, clave: str, sub: str | None = None) -> str:
        v = self.textos[clave]
        return (v[sub] if sub else v)[i]

    def dato(self, tipo: str, sitio: str, i: str) -> str:
        """«3.053 €» o «12,4 €» según precios.yaml, escrito como se escribe en cada idioma."""
        if tipo == "precio":
            n = self.precios["baleares"][0] if sitio == "baleares" else next(m["precio"] for m in self.municipios() if m["nombre"] == sitio)
            return dinero(n, i)
        n = self.precios["alquiler"][sitio][0]
        return f"€{numero(n, i, 2)}" if i == "en" else f"{numero(n, i, 1)}\u00a0€"

    def md(self, texto: str, i: str) -> Markup:
        def enlace(m: re.Match) -> str:
            tipo, clave, ancla = m.groups()
            return f"]({self.href(clave if tipo == 'pag' else f'{tipo}:{clave}', i)}{ancla or ''})"

        texto = _DATO.sub(lambda m: self.dato(m.group(1), m.group(2), i), str(texto or ""))
        h = markdown.markdown(_ENLACE.sub(enlace, texto), extensions=["tables", "sane_lists", "toc"], output_format="html")
        h = re.sub(r"(?<=\w)'(?=\w)", "’", h)
        h = re.sub(r"(\d) (%|€|m²)", "\\1\u00a0\\2", h)
        h = h.replace("<table>", '<div class="tabla"><table>').replace("</table>", "</table></div>")
        h = re.sub(r'<a href="(https?://[^"]+)"', r'<a rel="noopener" href="\1"', h)
        return Markup(h)

    def wa(self, i: str, texto: str | None = None) -> str:
        num = re.sub(r"\D", "", str(self.empresa.get("whatsapp_e164") or self.empresa.get("telefono_e164") or ""))
        return f"https://wa.me/{num}?text={quote(texto if texto is not None else self.t(i, 'msg_general'))}"

    def dibujo(self, nombre: str, i: str = "es") -> Markup:
        svg = self.dibujos[nombre]
        if nombre == "cartel" and i != "es":
            uno, dos, cuerpo = CARTEL[i]
            svg = svg.replace(">SE<", f">{uno}<").replace('font-size="40" text-anchor="middle" letter-spacing="2" class="r">VENDE<',
                                                        f'font-size="{cuerpo}" text-anchor="middle" letter-spacing="1" class="r">{dos}<')
        return Markup(svg)

    def foto(self, nombre: str, i: str, sizes: str = "100vw", carga: str = "lazy", clase: str = "") -> Markup:
        f = self.fotos[nombre]
        u = f"{self.base}/fotos/{nombre}"
        extra = ' fetchpriority="high"' if carga == "eager" else ' decoding="async"'
        return Markup(f'<img class="{clase}" src="{u}-800.webp" srcset="{u}-480.webp 480w, {u}-800.webp 800w, {u}-1200.webp 1200w" '
                      f'sizes="{sizes}" width="{f["w"]}" height="{f["h"]}" alt="{escape(f["alt"][i])}" loading="{carga}"{extra}>')

    # ── Precios y casas ───────────────────────────────────────
    def municipios(self, zona: str | None = None) -> list[dict]:
        return [dict(nombre=n, zona=z, precio=p, anual=a) for n, z, p, a in self.precios["municipios"] if zona in (None, z)]

    def casas_de(self, i: str, operacion: str | None = None, zona: str | None = None) -> list[dict]:
        out = []
        for c in self.casas:
            if i not in c or (operacion and c["operacion"] != operacion) or (zona and c["zona"] != zona):
                continue
            tramos = self.fiscal["itp"]["tramos"]
            out.append({**c, "tx": c[i], "url": self.href(f"casa:{c['clave']}", i), "dinero": dinero(c["precio"], i),
                        "impuesto": dinero(round(itp(c["precio"], tramos)), i) if c["operacion"] == "venta" else None})
        return out

    def tarjetas(self, i: str, n: int | None = None, categoria: str | None = None, menos: str | None = None) -> list[dict]:
        """Artículos publicados en ese idioma (los más recientes primero)."""
        arts = [a for a in self.vivos if a.idioma == i and a.clave != menos]
        if categoria:
            arts = [a for a in arts if a.categoria == categoria] + [a for a in arts if a.categoria != categoria]
        return [dict(a=a, url=self.href(a.clave, i), tema=TEMA_CATEGORIA[a.categoria], dibujo=DIBUJO_CATEGORIA[a.categoria],
                     categoria=self.t(i, "categorias", a.categoria), fecha=self.fecha(a.fecha, i)) for a in arts[:n]]

    def fecha(self, d: date, i: str) -> str:
        return fecha_larga(d, i, self.textos["meses"])

    # ── Construcción de páginas ───────────────────────────────
    def construir_paginas(self) -> list[Pagina]:
        out: list[Pagina] = []
        for i in IDIOMAS:
            ini = (self.t(i, "inicio"), self.ruta("inicio", i))
            for clave, d in self.paginas.items():
                if i not in d:
                    continue
                x = d[i]
                out.append(Pagina(clave, i, self.rutas[(clave, i)], d.get("plantilla", "servicio"), x["titulo"], x["descripcion"], x["h1"],
                                  {"x": x, "d": d}, d.get("tema", "marca"), d.get("dibujo", "pueblo"), d.get("modificado"),
                                  [] if clave == "inicio" else [ini, (x.get("menu") or sin_marcas(x["h1"]), self.rutas[(clave, i)])],
                                  en_sitemap=not d.get("oculta")))
            for clave, z in self.zonas.items():
                if i in z:
                    x = z[i]
                    zs = (self.paginas["zonas"][i]["menu"], self.ruta("zonas", i))
                    out.append(Pagina(f"zona:{clave}", i, self.rutas[(f"zona:{clave}", i)], "zona", x["titulo"], x["descripcion"], x["h1"],
                                      {"x": x, "d": z}, "mallorca", z.get("dibujo", "pueblo"), z.get("modificado"),
                                      [ini, zs, (x["nombre"], self.rutas[(f"zona:{clave}", i)])]))
            for c in self.casas_de(i):
                lista = "venta" if c["operacion"] == "venta" else "alquiler"
                r = self.rutas[(f"casa:{c['clave']}", i)]
                out.append(Pagina(f"casa:{c['clave']}", i, r, "casa", c["tx"]["titulo"], c["tx"]["descripcion"], c["tx"]["h1"], {"c": c},
                                  "vender", "casa", c.get("modificado"),
                                  [ini, (self.paginas[lista][i]["menu"], self.ruta(lista, i)), (sin_marcas(c["tx"]["h1"]), r)],
                                  imagen=f"/fotos/casas/{c['fotos'][0]}.jpg" if c.get("fotos") else None))
        for a in self.vivos:
            i = a.idioma
            r = self.rutas[(a.clave, i)]
            out.append(Pagina(a.clave, i, r, "articulo", a.titulo + ("" if len(a.titulo) > 46 else " | Isla Paraíso"), a.descripcion, a.titulo,
                              {"a": a}, TEMA_CATEGORIA[a.categoria], DIBUJO_CATEGORIA[a.categoria], a.modificado,
                              [(self.t(i, "inicio"), self.ruta("inicio", i)), (self.paginas["noticias"][i]["menu"], self.ruta("noticias", i)), (a.titulo, r)],
                              tipo_og="article"))
        return out

    # ── Datos estructurados ───────────────────────────────────
    def agencia_ld(self) -> dict:
        e = self.empresa
        d = {"@type": "RealEstateAgent", "@id": f"{self.origen}/#agencia", "name": self.marca["marca"]["nombre"], "url": f"{self.origen}/",
             "logo": f"{self.origen}/assets/avatar-instagram.png", "image": f"{self.origen}/fotos/catedral-1200.webp",
             "telephone": e.get("telefono_e164"), "email": e.get("email"),
             "address": {"@type": "PostalAddress", **e.get("direccion", {})},
             "areaServed": [{"@type": "AdministrativeArea", "name": "Illes Balears"}] + [{"@type": "Place", "name": z["es"]["nombre"]} for z in self.zonas.values()],
             "knowsLanguage": ["es", "ca", "en", "de"], "sameAs": [f"https://www.instagram.com/{self.marca['marca']['instagram_usuario']}/"] + list(e.get("perfiles") or [])}
        return d

    def ld(self, p: Pagina) -> Markup:
        g: list[dict] = [self.agencia_ld()]
        url = self.origen + p.ruta
        if p.clave == "inicio":
            g.append({"@type": "WebSite", "@id": f"{self.origen}/#web", "url": url, "name": self.marca["marca"]["nombre"],
                      "inLanguage": p.idioma, "publisher": {"@id": f"{self.origen}/#agencia"}})
        if p.migas:
            g.append({"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": n, "name": sin_marcas(t), "item": self.origen + r} for n, (t, r) in enumerate(p.migas, 1)]})
        faq = (p.datos.get("x") or {}).get("faq") if isinstance(p.datos.get("x"), dict) else None
        if faq:
            g.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": sin_marcas(f["p"]),
                      "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", str(self.md(f["r"], p.idioma))).strip()}} for f in faq]})
        if p.plantilla == "articulo":
            a: Articulo = p.datos["a"]
            g.append({"@type": "NewsArticle" if a.tipo == "noticia" else "Article", "headline": a.titulo, "description": a.descripcion,
                      "datePublished": a.fecha.isoformat(), "dateModified": a.modificado.isoformat(), "inLanguage": p.idioma,
                      "mainEntityOfPage": url, "image": self.origen + self.imagen_og(p), "author": {"@id": f"{self.origen}/#agencia"},
                      "publisher": {"@id": f"{self.origen}/#agencia"}, "citation": [f["url"] for f in a.fuentes]})
        if p.plantilla == "casa":
            c = p.datos["c"]
            g.append({"@type": "RealEstateListing", "name": sin_marcas(p.h1), "url": url, "description": p.descripcion, "inLanguage": p.idioma,
                      **({"image": [f"{self.origen}/fotos/casas/{f}.jpg" for f in c["fotos"]]} if c.get("fotos") else {}),
                      "offers": {"@type": "Offer", "price": c["precio"], "priceCurrency": "EUR", "availability": "https://schema.org/InStock",
                                 "seller": {"@id": f"{self.origen}/#agencia"}},
                      "contentLocation": {"@type": "Place", "address": {"@type": "PostalAddress", "addressLocality": c["municipio"],
                                          "addressRegion": "Illes Balears", "addressCountry": "ES"}}})
        if p.plantilla == "precios":
            g.append({"@type": "Dataset", "name": sin_marcas(p.h1), "description": p.descripcion, "url": url, "inLanguage": p.idioma,
                      "isBasedOn": self.precios["url"], "temporalCoverage": self.precios["fecha"].strftime("%Y-%m"), "spatialCoverage": "Illes Balears",
                      "creator": {"@id": f"{self.origen}/#agencia"}})
        texto = json.dumps({"@context": "https://schema.org", "@graph": g}, ensure_ascii=False, separators=(",", ":"))
        return Markup(texto.replace("</", "<\\/"))

    def imagen_og(self, p: Pagina) -> str:
        return p.imagen or f"/og/{p.clave.replace(':', '-')}-{p.idioma}.jpg"

    # ── Salida ────────────────────────────────────────────────
    def css(self) -> Markup:
        c = re.sub(r"/\*.*?\*/", "", (self.s.site_dir / "web" / "estilo.css").read_text(encoding="utf-8"), flags=re.S)
        c = re.sub(r"\s*([{};,>])\s*", r"\1", re.sub(r"\s+", " ", c)).replace(";}", "}").strip()
        return Markup(c.replace("url(fuentes/", f"url({self.base}/fuentes/"))

    def contexto(self, p: Pagina) -> dict:
        i = p.idioma
        return dict(
            p=p, i=i, w=self, marca=self.marca["marca"], empresa=self.empresa, temas=self.marca["temas"], base=self.base, origen=self.origen,
            t=lambda clave, sub=None: self.t(i, clave, sub), u=lambda clave: self.href(clave, i), md=lambda x: self.md(x, i),
            foto=lambda n, sizes="100vw", carga="lazy", clase="": self.foto(n, i, sizes, carga, clase),
            dibujo=lambda n: self.dibujo(n, i),
            dinero=lambda n: dinero(n, i), num=lambda n, d=0: numero(n, i, d), pct=lambda n, signo=False: porcentaje(n, i, signo),
            fecha=lambda d: self.fecha(d, i), wa=lambda x=None: self.wa(i, x), nav=NAV, idiomas=IDIOMAS, indexable=self.indexable,
            paginas=self.paginas, zonas=self.zonas, ld=self.ld(p), css=self._css, js=self._js, csp=politica(self._js), og=self.origen + self.imagen_og(p), anio=self.hoy.year,
            alternos=self.alternos(p.clave), sin_marcas=sin_marcas, local=LOCAL, **p.datos)

    def construir(self, out: Path) -> list[Pagina]:
        self._css, self._js = self.css(), Markup(re.sub(r"\n\s*\n+", "\n", (self.s.site_dir / "web" / "web.js").read_text(encoding="utf-8").strip()))
        paginas = self.construir_paginas()
        for p in paginas:
            destino = out / p.ruta.lstrip("/") / "index.html"
            destino.parent.mkdir(parents=True, exist_ok=True)
            html = self.env.get_template(f"{p.plantilla}.html.j2").render(**self.contexto(p))
            destino.write_text(re.sub(r"\n\s*\n+", "\n", html), encoding="utf-8")
        p404 = Pagina("404", "es", "/404.html", "404", "Página no encontrada | Isla Paraíso", "Esta página no existe.", "Aquí no hay *nadie en casa*",
                      {}, "marca", "puerta", en_sitemap=False)
        (out / "404.html").write_text(self.env.get_template("404.html.j2").render(**{**self.contexto(p404), "alternos": {}, "indexable": False}), encoding="utf-8")
        self.sitemap(out, paginas)
        for i in IDIOMAS:
            self.rss(out, i)
        (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {self.origen}/sitemap.xml\n" if self.indexable
                                        else "User-agent: *\nAllow: /\n", encoding="utf-8")
        if self.indexable:
            k = buscadores.clave(self.origen)
            (out / f"{k}.txt").write_text(k, encoding="utf-8")
        return paginas

    def sitemap(self, out: Path, paginas: list[Pagina]) -> None:
        filas = []
        for p in paginas:
            if not p.en_sitemap:
                continue
            alt = self.alternos(p.clave)
            enl = "".join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{xml(self.origen + r)}"/>' for l, r in alt.items()) if len(alt) > 1 else ""
            mod = p.modificado
            if p.clave in ("inicio", "noticias"):
                fechas = [a.modificado for a in self.vivos if a.idioma == p.idioma]
                mod = max(fechas) if fechas else mod
            filas.append(f"<url><loc>{xml(self.origen + p.ruta)}</loc>" + (f"<lastmod>{mod.isoformat()}</lastmod>" if mod else "") + enl + "</url>")
        (out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                                         'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(filas) + "\n</urlset>\n", encoding="utf-8")

    def rss(self, out: Path, i: str) -> None:
        arts = [a for a in self.vivos if a.idioma == i][:20]
        r = self.ruta("noticias", i)
        items = "".join(
            f"<item><title>{xml(a.titulo)}</title><link>{xml(self.origen + self.rutas[(a.clave, i)])}</link><guid>{xml(self.origen + self.rutas[(a.clave, i)])}</guid>"
            f"<pubDate>{format_datetime(datetime.combine(a.fecha, time(8), timezone.utc))}</pubDate><description>{xml(a.descripcion)}</description></item>" for a in arts)
        destino = out / r.lstrip("/") / "rss.xml"
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{xml(self.marca["marca"]["nombre"])}</title>'
                           f"<link>{xml(self.origen + r)}</link><description>{xml(self.paginas['noticias'][i]['descripcion'])}</description>"
                           f"<language>{i}</language>{items}</channel></rss>\n", encoding="utf-8")


def imagenes_og(w: Web, paginas: list[Pagina], out: Path, cache_dir: Path | None = None) -> int:
    """Imagen de 1200 × 630 para cada página: la que sale al compartirla por WhatsApp o en redes."""
    from playwright.sync_api import sync_playwright

    from .navegador import abrir

    destino = out / "og"
    destino.mkdir(parents=True, exist_ok=True)
    cache = Path(cache_dir) / "og" if cache_dir else None
    if cache:
        cache.mkdir(parents=True, exist_ok=True)
    plantilla = w.env.get_template("og.html.j2")
    fuentes = (w.s.site_dir / "fuentes").resolve().as_uri()
    logo = (w.s.root / "brand" / "logo-claro.svg").read_text(encoding="utf-8")
    pendientes = []
    for p in paginas:
        if p.imagen:
            continue
        html = plantilla.render(p=p, tema=w.marca["temas"][p.tema], dibujo=w.dibujo(p.dibujo, p.idioma), logo=Markup(logo), fuentes=fuentes)
        archivo = destino / Path(w.imagen_og(p)).name
        huella = hashlib.sha256(html.replace(fuentes, "").encode()).hexdigest()[:20]
        guardada = cache / f"{huella}.jpg" if cache else None
        if guardada and guardada.exists():
            shutil.copy2(guardada, archivo)
        else:
            pendientes.append((html, archivo, guardada))
    if pendientes:
        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
            navegador = abrir(pw)
            hoja = navegador.new_page(viewport={"width": 1200, "height": 630})
            temporal = Path(tmp) / "og.html"
            for html, archivo, guardada in pendientes:
                temporal.write_text(html, encoding="utf-8")
                hoja.goto(temporal.as_uri(), wait_until="load")
                hoja.evaluate("document.fonts.ready")
                hoja.screenshot(path=str(archivo), type="jpeg", quality=82)
                if guardada:
                    shutil.copy2(archivo, guardada)
            navegador.close()
    return len(pendientes)


def validar(settings: Settings) -> list[str]:
    """Errores de contenido de la web (vacío = todo bien)."""
    try:
        w = Web(settings, hoy=date(2999, 1, 1))   # con todo publicado, también lo programado
    except (KeyError, ValueError, TypeError) as exc:
        return [f"web: {exc}"]
    e = validar_articulos(w.articulos)
    rutas: dict[str, str] = {}
    for p in w.construir_paginas():
        n = f"web [{p.clave} · {p.idioma}]"
        if p.ruta in rutas:
            e.append(f"{n}: la dirección {p.ruta} ya la usa {rutas[p.ruta]}")
        rutas[p.ruta] = p.clave
        if not 20 <= len(p.titulo) <= 92:
            e.append(f"{n}: el título tiene {len(p.titulo)} caracteres")
        elif p.plantilla != "articulo" and len(p.titulo) > 68:
            e.append(f"{n}: el título tiene {len(p.titulo)} caracteres (máximo 68)")
        if p.en_sitemap and not 70 <= len(p.descripcion) <= 165:
            e.append(f"{n}: la descripción tiene {len(p.descripcion)} caracteres (entre 70 y 165)")
        if p.dibujo not in w.dibujos:
            e.append(f"{n}: no existe el dibujo «{p.dibujo}»")
        x = p.datos.get("x") or {}
        textos = [x.get("cuerpo", ""), *(f["r"] for f in x.get("faq") or [])] if isinstance(x, dict) else []
        if "a" in p.datos:
            textos = [p.datos["a"].cuerpo]
        for texto in textos:
            for tipo, sitio in _DATO.findall(texto):
                try:
                    w.dato(tipo, sitio, p.idioma)
                except (KeyError, StopIteration):
                    e.append(f"{n}: «{{{tipo}:{sitio}}}» no está en content/web/precios.yaml")
            for tipo, clave, _ in _ENLACE.findall(texto):
                k = clave if tipo == "pag" else f"{tipo}:{clave}"
                if (k, p.idioma) not in w.rutas and (k, "es") not in w.rutas:
                    e.append(f"{n}: enlaza a «{tipo}:{clave}», que no existe")
                elif tipo == "art":
                    tope = p.datos["a"].fecha if "a" in p.datos else hoy_mallorca()
                    if not any(a.clave == k and a.idioma in (p.idioma, "es") and a.fecha <= tope for a in w.articulos):
                        e.append(f"{n}: enlaza a «{k}», que se publica más tarde")
    for clave, d in w.paginas.items():
        for i in IDIOMAS:
            if i not in d and not d.get("solo"):
                e.append(f"web [{clave}]: falta el idioma {i}")
    for _, z, *_ in w.precios["municipios"]:
        if z not in w.zonas:
            e.append(f"web: precios.yaml usa la zona «{z}», que no existe")
    return e
