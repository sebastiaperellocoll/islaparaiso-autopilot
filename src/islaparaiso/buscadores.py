"""Avisa de las páginas nuevas o cambiadas a Bing y a los demás buscadores que usan IndexNow.

Google no lo usa: se entera por el mapa del sitio (sitemap.xml) que se da de alta una vez en Search Console.
La clave no es secreta: es un archivo público de la web que demuestra que el aviso lo manda su dueño.
Solo funciona con el dominio propio; mientras la web está en github.io no hace nada.
"""
from __future__ import annotations

import hashlib
import re
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlsplit

SERVICIO = "https://api.indexnow.org/indexnow"


def clave(origen: str) -> str:
    return hashlib.sha256(f"indexnow {urlsplit(origen).hostname}".encode()).hexdigest()[:32]


def recientes(mapa: str, hoy: date, dias: int = 2) -> list[str]:
    """Direcciones del sitemap cambiadas en los últimos días."""
    desde = hoy - timedelta(days=dias)
    out = []
    for bloque in re.findall(r"<url>(.*?)</url>", mapa, re.S):
        loc, mod = re.search(r"<loc>(.*?)</loc>", bloque), re.search(r"<lastmod>(.*?)</lastmod>", bloque)
        if loc and mod and desde <= date.fromisoformat(mod.group(1)) <= hoy:
            out.append(loc.group(1).replace("&amp;", "&"))
    return out


def en_linea(origen: str) -> bool:
    """¿El dominio ya enseña esta web? (antes de cambiar las DNS todavía sale la de antes)"""
    import requests

    k = clave(origen)
    try:
        return requests.get(f"{origen}/{k}.txt", timeout=20).text.strip() == k
    except requests.RequestException:
        return False


def avisar(out: Path, origen: str, hoy: date, dias: int = 2, enviar=None, comprobar=en_linea) -> str:
    if not (out / f"{clave(origen)}.txt").exists() or not comprobar(origen):
        return "La web aún no está en su dominio: no se avisa a ningún buscador."
    urls = recientes((out / "sitemap.xml").read_text(encoding="utf-8"), hoy, dias)
    if not urls:
        return "No hay páginas nuevas ni cambiadas."
    if enviar is None:
        import requests

        enviar = requests.post
    k = clave(origen)
    r = enviar(SERVICIO, json={"host": urlsplit(origen).hostname, "key": k, "keyLocation": f"{origen}/{k}.txt", "urlList": urls}, timeout=30)
    return f"IndexNow: {len(urls)} páginas enviadas (respuesta {r.status_code})."
