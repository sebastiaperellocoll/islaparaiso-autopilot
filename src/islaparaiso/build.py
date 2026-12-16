"""Construye la carpeta dist/: la web, la página de enlaces (link en bio) y las imágenes y vídeos de cada pieza.

dist/ se publica tal cual en GitHub Pages y sus URL son las que Instagram descarga al publicar.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from datetime import date
from pathlib import Path
from urllib.parse import quote, urlparse

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .config import Settings, load_yaml
from .content import Post, load_posts, validate_posts
from .links import enlace
from .render import Renderer


def contacto(brand: dict, mensaje: str, asunto: str) -> str:
    """WhatsApp con el mensaje escrito si hay número; si no, un correo con asunto y mensaje."""
    empresa = brand.get("empresa", {})
    wa = "".join(c for c in str(empresa.get("whatsapp_e164") or "") if c.isdigit())
    if wa:
        return f"https://wa.me/{wa}?text={quote(mensaje)}"
    return f"mailto:{empresa.get('email', '')}?subject={quote(asunto)}&body={quote(mensaje)}"


def botones(brand: dict) -> list[dict]:
    """Los cuatro caminos de la página de enlaces: uno por cada público de la cuenta."""
    return [
        {"tema": "vender", "es": "Quiero vender mi casa", "en": "I want to sell my property",
         "url": contacto(brand, "Hola, os he visto en Instagram. Quiero vender una propiedad en: ", "Quiero vender mi casa")},
        {"tema": "comprar", "es": "Busco casa para comprar", "en": "See properties for sale", "url": enlace(brand, "venta", contenido="enlaces")},
        {"tema": "alquilar", "es": "Quiero alquilar mi piso o casa", "en": "I want to let my property",
         "url": contacto(brand, "Hola, os he visto en Instagram. Quiero alquilar una propiedad en: ", "Quiero alquilar mi propiedad")},
        {"tema": "extranjeros", "es": "Vivo fuera y quiero comprar en Mallorca", "en": "I live abroad and want to buy in Mallorca",
         "url": contacto(brand, "Hello, I found you on Instagram. I'm looking for a property in Mallorca. Area and budget: ",
                         "Looking for a property in Mallorca")},
    ]


def build_site(settings: Settings, out: Path, today: date | None = None, og: bool = False,
               cache_dir: Path | None = None) -> Path:
    """La web entera (cuatro idiomas), la página de enlaces de Instagram y los archivos que comparten."""
    from .web import Web, imagenes_og

    out.mkdir(parents=True, exist_ok=True)
    web = Web(settings, hoy=today)
    paginas = web.construir(out)

    env = Environment(loader=FileSystemLoader(str(settings.site_dir)), autoescape=select_autoescape(["html", "j2"]),
                      trim_blocks=True, lstrip_blocks=True)
    brand = settings.brand
    empresa = brand.get("empresa", {})
    dibujo = (settings.dibujos_dir / "pueblo.svg").read_text(encoding="utf-8")
    common = {"brand": brand, "empresa": empresa, "base_url": settings.public_base_url, "base": web.base, "botones": botones(brand),
              "web": enlace(brand, "web", contenido="enlaces"), "anio": (today or date.today()).year, "dibujo": dibujo,
              "whatsapp": contacto(brand, "Hola, os he visto en Instagram. ", "Hola") if empresa.get("whatsapp_e164") else ""}
    enlaces = out / "enlaces" / "index.html"
    enlaces.parent.mkdir(parents=True, exist_ok=True)
    enlaces.write_text(env.get_template("enlaces.html.j2").render(**common), encoding="utf-8")

    assets = out / "assets"
    (assets / "fonts").mkdir(parents=True, exist_ok=True)
    brand_dir = settings.root / "brand"
    for name in ("logo.svg", "logo-claro.svg", "simbolo.svg", "avatar-instagram.png"):
        shutil.copy2(brand_dir / name, assets / name)
    for font in settings.fonts_dir.iterdir():
        shutil.copy2(font, assets / "fonts" / font.name)
    for carpeta in ("fuentes", "fotos"):
        shutil.copytree(settings.site_dir / carpeta, out / carpeta, dirs_exist_ok=True)
    if og:
        imagenes_og(web, paginas, out, cache_dir)
    (out / ".nojekyll").write_text("", encoding="utf-8")
    # Dominio propio en GitHub Pages: el archivo CNAME lo configura solo.
    host = urlparse(str((brand.get("publicacion") or {}).get("url_base") or "")).hostname or ""
    if host and not host.endswith(".github.io"):
        (out / "CNAME").write_text(host + "\n", encoding="utf-8")
    if web.google_archivo:   # Google Search Console lo busca en la raíz y lo vuelve a mirar de vez en cuando
        (out / web.google_archivo).write_text(f"google-site-verification: {web.google_archivo}", encoding="utf-8")
    return out / "index.html"


def _digest(post: Post, settings: Settings, catalog: dict | None = None) -> str:
    """Huella del contenido + plantillas: si no cambia, no hace falta volver a generar la pieza.

    En los reels cuenta también el montaje de vídeo y los clips (y si ya están descargados: cuando un
    clip que faltaba llega, la pieza se vuelve a generar con él).
    """
    from .clips import available, load_clips

    h = hashlib.sha256()
    # El texto de Instagram no está en la imagen: cambiarlo no obliga a repetirla
    h.update(json.dumps({k: v for k, v in post.raw.items() if k in ("tema", "formato", "diapositivas")},
                        sort_keys=True, ensure_ascii=False, default=str).encode())
    for f in sorted(settings.templates_dir.rglob("*")):
        if f.is_file():
            h.update(f.read_bytes())
    marca = settings.brand
    # De la empresa, en las imágenes solo salen el teléfono y el número de registro: cambiar el correo o el NIF
    # no obliga a repetirlas.
    empresa = {k: marca.get("empresa", {}).get(k) for k in ("telefono", "registro_agentes")}
    h.update(json.dumps([marca.get("temas"), marca.get("legal", {}).get("pie_imagen"), empresa],
                        sort_keys=True, ensure_ascii=False).encode())
    h.update((Path(__file__).parent / "render.py").read_bytes())
    if post.formato == "reel":
        h.update((Path(__file__).parent / "video.py").read_bytes())
        catalog = catalog if catalog is not None else load_clips(settings)
        for s in post.slides:
            cid = s.data.get("clip")
            if cid:
                clip = catalog.get(str(cid))
                h.update((clip.fingerprint() if clip else f"?{cid}").encode())
                h.update(b"1" if clip and available(settings, clip) else b"0")
    return h.hexdigest()[:16]


def build_media(settings: Settings, out: Path, only: list[str] | None = None, limit: int | None = None,
                make_video: bool = True, cache_dir: Path | None = None) -> dict:
    from .clips import load_clips, validate_clips

    posts = load_posts(settings.content_file)
    catalog = load_clips(settings)
    errors = validate_posts(posts, load_yaml(settings.hashtags_file), clips=catalog, dibujos=settings.dibujos())
    errors += validate_clips(catalog)
    if errors:
        raise ValueError("Hay errores en content/posts.yaml:\n  - " + "\n  - ".join(errors))
    if only:
        posts = [p for p in posts if p.id in set(only)]
    if limit:
        posts = posts[:limit]
    media_root = out / "media"
    media_root.mkdir(parents=True, exist_ok=True)
    manifest: dict = {"posts": {}}
    warnings: list[str] = []
    notes: list[str] = []
    cache_dir = Path(cache_dir) if cache_dir else None
    with Renderer(settings) as renderer:
        for post in posts:
            digest = _digest(post, settings, catalog)
            cached = cache_dir / post.id if cache_dir else None
            if cached and (cached / ".digest").exists() and (cached / ".digest").read_text() == digest:
                shutil.copytree(cached, media_root / post.id, dirs_exist_ok=True)
                files = sorted(f.name for f in (media_root / post.id).iterdir() if not f.name.startswith("."))
                manifest["posts"][post.id] = {"formato": post.formato, "files": files, "digest": digest, "cache": True}
                continue
            res = renderer.render_post(post, media_root, make_video=make_video)
            warnings += res.warnings or []
            notes += res.notes or []
            (media_root / post.id / ".digest").write_text(digest)
            if cached:
                if cached.exists():
                    shutil.rmtree(cached)
                shutil.copytree(media_root / post.id, cached)
            files = sorted(f.name for f in (media_root / post.id).iterdir() if not f.name.startswith("."))
            manifest["posts"][post.id] = {"formato": post.formato, "files": files, "digest": digest}
            print(f"  ✓ {post.id} ({post.formato}, {len(post.slides)} diapositiva/s)")
    (media_root / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"posts": len(manifest["posts"]), "warnings": warnings, "notes": notes}
