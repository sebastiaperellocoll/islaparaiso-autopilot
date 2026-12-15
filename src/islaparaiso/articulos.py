"""Noticias y guías de la web (content/articulos/<idioma>/AAAA-MM-DD-direccion.md).

Cada artículo es un archivo Markdown con una cabecera entre líneas «---»:

    ---
    titulo: "El precio de la vivienda en Baleares sube un 10,5 %"     # máx. 90 caracteres
    fecha: 2026-12-15            # antes de ese día no aparece en la web
    grupo: precio-vivienda-3t    # opcional: el mismo en todos los idiomas de una misma noticia
    categoria: mercado           # mercado | normativa | fiscalidad | vender | comprar | alquilar | extranjeros | mallorca
    tipo: noticia                # noticia | guia
    descripcion: "Entre 70 y 165 caracteres: es el texto que enseña Google."
    esencial: ["Idea 1", "Idea 2", "Idea 3"]          # de 2 a 4 frases: el recuadro «En corto»
    fuentes:
      - nombre: "INE, Índice de Precios de Vivienda"
        url: "https://…"
    ---
    Texto en Markdown. Enlaces internos: [vender tu casa](pag:vender), [Inca](zona:inca), [otra noticia](art:grupo).

La carpeta es el idioma (es, en, de, ca) y el nombre del archivo, la fecha y la dirección. Los artículos
con fecha futura esperan: la web se regenera cada mañana y los publica el día que toca.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

IDIOMAS = ("es", "en", "de", "ca")
CATEGORIAS = ("mercado", "normativa", "fiscalidad", "vender", "comprar", "alquilar", "extranjeros", "mallorca")
TIPOS = ("noticia", "guia")
_CABECERA = re.compile(r"\A---\s*\n(.*?)\n---\s*\n(.*)\Z", re.S)
_NOMBRE = re.compile(r"^(\d{4}-\d{2}-\d{2})-([a-z0-9]+(?:-[a-z0-9]+)*)\.md$")


def hoy_mallorca() -> date:
    return datetime.now(ZoneInfo("Europe/Madrid")).date()


@dataclass
class Articulo:
    idioma: str
    slug: str
    titulo: str
    fecha: date
    categoria: str
    tipo: str
    descripcion: str
    cuerpo: str
    grupo: str = ""
    esencial: list[str] = field(default_factory=list)
    fuentes: list[dict] = field(default_factory=list)
    actualizado: date | None = None
    archivo: Path | None = None

    @property
    def clave(self) -> str:
        return "art:" + (self.grupo or self.slug)

    @property
    def modificado(self) -> date:
        return self.actualizado or self.fecha

    @property
    def palabras(self) -> int:
        return len(re.findall(r"\w+", self.cuerpo))

    @property
    def minutos(self) -> int:
        return max(1, math.ceil(self.palabras / 200))


def cargar_articulo(path: Path) -> Articulo:
    m, n = _CABECERA.match(path.read_text(encoding="utf-8")), _NOMBRE.match(path.name)
    if not m:
        raise ValueError(f"{path.name}: falta la cabecera entre líneas «---»")
    if not n:
        raise ValueError(f"{path.name}: el nombre tiene que ser AAAA-MM-DD-direccion.md, en minúsculas y sin acentos")
    meta = yaml.safe_load(m.group(1)) or {}
    fecha = meta.get("fecha") or date.fromisoformat(n.group(1))
    act = meta.get("actualizado")
    return Articulo(
        idioma=path.parent.name, slug=n.group(2), titulo=str(meta.get("titulo") or "").strip(),
        fecha=fecha if isinstance(fecha, date) else date.fromisoformat(str(fecha)),
        categoria=str(meta.get("categoria") or "").strip(), tipo=str(meta.get("tipo") or "guia").strip(),
        descripcion=" ".join(str(meta.get("descripcion") or "").split()), cuerpo=m.group(2).strip() + "\n",
        grupo=str(meta.get("grupo") or "").strip(), esencial=[str(x) for x in meta.get("esencial") or []],
        fuentes=list(meta.get("fuentes") or []),
        actualizado=(act if isinstance(act, date) or act is None else date.fromisoformat(str(act))), archivo=path)


def cargar_articulos(carpeta: Path) -> list[Articulo]:
    return [cargar_articulo(p) for i in IDIOMAS for p in sorted((carpeta / i).glob("*.md"))]


def publicados(arts: list[Articulo], idioma: str | None = None, hoy: date | None = None) -> list[Articulo]:
    hoy = hoy or hoy_mallorca()
    return sorted((a for a in arts if a.fecha <= hoy and idioma in (None, a.idioma)),
                  key=lambda a: (a.fecha, a.slug), reverse=True)


def validar_articulos(arts: list[Articulo]) -> list[str]:
    errores: list[str] = []
    vistos: set[tuple] = set()
    for a in arts:
        n = f"articulos/{a.idioma}/{a.archivo.name if a.archivo else a.slug}"
        for clave in ((a.idioma, a.slug), (a.idioma, a.clave)):
            if clave in vistos:
                errores.append(f"{n}: «{clave[1]}» está repetido en {a.idioma}")
        vistos |= {(a.idioma, a.slug), (a.idioma, a.clave)}
        if not a.titulo or len(a.titulo) > 90:
            errores.append(f"{n}: el título tiene {len(a.titulo)} caracteres (entre 1 y 90)")
        if a.categoria not in CATEGORIAS:
            errores.append(f"{n}: categoría «{a.categoria}» desconocida ({', '.join(CATEGORIAS)})")
        if a.tipo not in TIPOS:
            errores.append(f"{n}: tipo «{a.tipo}» desconocido ({', '.join(TIPOS)})")
        if not 70 <= len(a.descripcion) <= 165:
            errores.append(f"{n}: la descripción tiene {len(a.descripcion)} caracteres (entre 70 y 165)")
        if not 2 <= len(a.esencial) <= 4:
            errores.append(f"{n}: «esencial» necesita de 2 a 4 frases")
        if not a.fuentes:
            errores.append(f"{n}: añade al menos una fuente")
        for f in a.fuentes:
            if not isinstance(f, dict) or not f.get("nombre") or not str(f.get("url", "")).startswith("https://"):
                errores.append(f"{n}: cada fuente necesita «nombre» y una «url» que empiece por https://")
        if a.palabras < 220:
            errores.append(f"{n}: el texto es demasiado corto ({a.palabras} palabras, mínimo 220)")
    return errores
