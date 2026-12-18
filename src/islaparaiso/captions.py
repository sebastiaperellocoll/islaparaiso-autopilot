"""Construcción del texto (caption) de cada publicación de Instagram, en castellano e inglés."""
from __future__ import annotations

import re

from .content import Post

MAX_CAPTION = 2200
MAX_HASHTAGS_IG = 5   # límite de Instagram desde diciembre de 2025


def hashtags_for(post: Post, hashtag_sets: dict, limit: int = MAX_HASHTAGS_IG) -> list[str]:
    key = post.hashtags or post.tema
    tags = list(hashtag_sets.get(key) or hashtag_sets.get(post.tema) or [])
    tags += list(hashtag_sets.get("siempre") or [])
    clean: list[str] = []
    for t in tags:
        t = t.strip()
        if not t:
            continue
        if not t.startswith("#"):
            t = "#" + t
        if t.lower() not in {c.lower() for c in clean}:
            clean.append(t)
    return clean[: min(limit, MAX_HASHTAGS_IG)]


def pie_imagen(brand: dict) -> str:
    """Pie de las imágenes; con el número de registro de agente inmobiliario, si lo hay."""
    base = str(brand.get("legal", {}).get("pie_imagen", "")).strip()
    reg = str(brand.get("empresa", {}).get("registro_agentes") or "").strip()
    return f"{base} · Reg. agentes n.º {reg}" if reg else base


def pie_texto(brand: dict) -> str:
    base = " ".join(str(brand.get("legal", {}).get("pie_texto", "")).split())
    reg = str(brand.get("empresa", {}).get("registro_agentes") or "").strip()
    if reg:
        base += f" Registro oficial de agentes inmobiliarios de las Illes Balears n.º {reg}."
    return base


def build_caption(post: Post, brand: dict, hashtag_sets: dict) -> str:
    """Castellano primero y, debajo, la versión en inglés. El enlace, el teléfono, los hashtags y el pie
    se añaden solos."""
    tema = (brand.get("temas") or {}).get(post.tema) or {}
    empresa = brand.get("empresa", {})
    raw = post.raw
    emoji = tema.get("emoji", "👉")
    cta = str(raw.get("cta") or tema.get("cta") or "Escríbenos").strip()
    cta_en = str(raw.get("cta_en") or tema.get("cta_en") or "Write to us").strip()
    tel = str(empresa.get("telefono") or "").strip()
    tel_int = str(empresa.get("telefono_e164") or "").strip()
    tel_int = re.sub(r"^\+34(\d{3})(\d{2})(\d{2})(\d{2})$", r"+34 \1 \2 \3 \4", tel_int) or tel

    partes: list[str] = [post.gancho.strip(), "(English below 🇬🇧)"]
    if post.cuerpo:
        partes += ["", post.cuerpo.strip()]
    compartir = str(raw.get("compartir") or "").strip()
    if compartir:
        partes += ["", f"📩 {compartir}"]
    # «cta_linea»: la frase entera de la llamada a la acción (p. ej. con una palabra clave para escribir).
    linea = str(raw.get("cta_linea") or tema.get("cta_linea") or "").strip()
    linea_en = str(raw.get("cta_linea_en") or tema.get("cta_linea_en") or "").strip()
    if linea and tel:
        partes += ["", f"{emoji} " + linea.replace("{tel}", tel)]
    else:
        partes += ["", f"{emoji} {cta}: enlace en la bio" + (f" o {tel}." if tel else ".")]
    if post.ingles:
        partes += ["", "🇬🇧 " + post.ingles.strip()]
        compartir_en = str(raw.get("compartir_en") or "").strip()
        if compartir_en:
            partes += ["", f"📩 {compartir_en}"]
        if linea_en and tel_int:
            partes += ["", f"{emoji} " + linea_en.replace("{tel}", tel_int)]
        else:
            partes += ["", f"{emoji} {cta_en}: link in bio" + (f" or {tel_int}." if tel_int else ".")]
    if post.fuentes:
        partes += ["", "Fuentes / Sources: " + "; ".join(post.fuentes) + "."]
    tags = hashtags_for(post, hashtag_sets, int(brand.get("instagram", {}).get("max_hashtags", MAX_HASHTAGS_IG)))
    if tags:
        partes += ["", " ".join(tags)]
    legal = pie_texto(brand)
    if legal:
        partes += ["", "—", legal]
    texto = re.sub(r"\n{3,}", "\n\n", "\n".join(partes).strip())
    return re.sub(r"(?<=\w)'(?=\w)", "\u2019", texto)   # apóstrofo tipográfico: it's → it’s


def caption_problems(caption: str) -> list[str]:
    problems = []
    if len(caption) > MAX_CAPTION:
        problems.append(f"texto demasiado largo: {len(caption)} caracteres (máximo {MAX_CAPTION})")
    n_tags = len(re.findall(r"(?<!\w)#\w+", caption))
    if n_tags > MAX_HASHTAGS_IG:
        problems.append(f"demasiados hashtags: {n_tags} (máximo {MAX_HASHTAGS_IG})")
    n_mentions = len(re.findall(r"(?<!\w)@\w+", caption))
    if n_mentions > 20:
        problems.append(f"demasiadas menciones: {n_mentions} (máximo 20)")
    return problems
