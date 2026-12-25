"""Orquestación: decide qué toca publicar ahora y lo publica en Instagram."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import requests

from .captions import build_caption, caption_problems
from .config import Settings, load_yaml
from .content import Post, load_posts, validate_posts
from .instagram import InstagramClient, InstagramError, otra_cuenta
from .scheduler import Slot, next_post, open_slot, tz, upcoming_slot
from .state import State

MAX_FAILURES_PER_POST = 3


@dataclass
class Outcome:
    status: str                 # published | dry-run | idle | skipped | error
    message: str
    post_id: str | None = None
    permalink: str | None = None


def media_urls(post: Post, base_url: str) -> dict:
    base = f"{base_url.rstrip('/')}/media/{post.id}"
    if post.formato == "reel":
        return {"video": f"{base}/reel.mp4", "cover": f"{base}/cover.jpg"}
    n = len(post.slides)
    return {"images": [f"{base}/{i:02d}.jpg" for i in range(1, n + 1)]}


def check_urls(urls: dict, session: Any = None, timeout: int = 20) -> list[str]:
    """Comprueba que Instagram podrá descargar los archivos (deben ser públicos)."""
    session = session or requests.Session()
    missing = []
    flat = urls.get("images", []) + [u for k, u in urls.items() if k in ("video", "cover")]
    for u in flat:
        try:
            r = session.head(u, timeout=timeout, allow_redirects=True)
            if r.status_code >= 400:
                missing.append(f"{u} ({r.status_code})")
        except requests.RequestException as exc:
            missing.append(f"{u} ({exc.__class__.__name__})")
    return missing


def preflight(settings: Settings, need_credentials: bool = True, need_base_url: bool = True) -> list[str]:
    """Problemas que impiden publicar (vacío = todo listo)."""
    problems = []
    if need_base_url and not settings.public_base_url:
        problems.append("Falta publicacion.url_base en config/brand.yaml: la dirección pública de las piezas (GitHub Pages).")
    if need_credentials:
        if not settings.get_env("IG_ACCESS_TOKEN"):
            problems.append("Falta el secreto IG_ACCESS_TOKEN.")
        # IG_USER_ID es opcional: el sistema lo saca del propio token (Instagram Login o Unified Login).
    return problems


def make_client(settings: Settings, resolve_user: bool = True) -> InstagramClient:
    from .tokenstore import current_token

    from .instagram import host_for_token

    ig = settings.brand.get("instagram", {})
    token = current_token(settings)
    client = InstagramClient(
        ig_user_id=settings.get_env("IG_USER_ID") or "",
        access_token=token,
        host=host_for_token(token, ig.get("api_host", "graph.instagram.com")),
        version=ig.get("api_version", "v25.0"),
        mark_ai=bool(ig.get("marcar_contenido_ia", False)),
    )
    if resolve_user:
        fijar_cuenta(client, str((settings.brand.get("marca") or {}).get("instagram_usuario") or ""))
    return client


def fijar_cuenta(client: InstagramClient, esperada: str) -> None:
    """Deja en el cliente la cuenta de la marca y comprueba que es esa. Si el token es de otra, no sigue."""
    if client.ig_user_id:                       # secreto IG_USER_ID puesto a mano
        usuario = client.whoami().get("username")
    elif client.host == "graph.instagram.com":  # Instagram Login: el token ya dice de qué cuenta es
        yo = client.me()
        client.ig_user_id, usuario = str(yo["user_id"]), yo.get("username")
    else:                                       # Unified Login / Facebook Login: se busca entre las del token
        client.ig_user_id, usuario = client.resolve_facebook_account(esperada or None), esperada
    if esperada and usuario and usuario.lower() != esperada.lower().lstrip("@"):
        raise InstagramError(otra_cuenta(f"@{usuario}", esperada))


def web_desplegada(base_url: str, session: Any = None, timeout: int = 20) -> bool:
    """¿Responde la web que sirve las piezas? Si no, el problema no es de la pieza que toca."""
    try:
        return (session or requests.Session()).head(base_url.rstrip("/") + "/", timeout=timeout,
                                                    allow_redirects=True).status_code < 400
    except requests.RequestException:
        return False


def _preparar(settings: Settings, client: InstagramClient | None, http: Any) -> tuple[InstagramClient | None, str | None]:
    """Cuenta y web listas para publicar: (cliente, None) o (None, problema). Estos problemas no se apuntan a la
    pieza: si no, un token mal puesto iría apartando una tras otra todas las publicaciones de la cola."""
    if not web_desplegada(settings.public_base_url, session=http):
        return (None, f"Instagram no podrá descargar las piezas: {settings.public_base_url} no responde. ¿El repositorio "
                      "es público y ha terminado «Web y piezas»?")
    try:
        return (client or make_client(settings), None)
    except (InstagramError, ValueError) as exc:
        return (None, f"No se puede usar la cuenta de Instagram: {exc}")


def _load(settings: Settings) -> tuple[list[Post], dict]:
    posts = load_posts(settings.content_file)
    hashtags = load_yaml(settings.hashtags_file)
    errors = validate_posts(posts, hashtags)
    if errors:
        raise ValueError("Hay errores en content/posts.yaml:\n  - " + "\n  - ".join(errors))
    return posts, hashtags


def music_query(post: Post, brand: dict) -> tuple[bool, str | None, bool]:
    """(activa, búsqueda, si vale la música en tendencia cuando la búsqueda no da nada) para un reel."""
    cfg = (brand.get("instagram") or {}).get("musica_reels") or {}
    propia = post.raw.get("musica")
    if not cfg.get("activa") or propia is False:
        return (False, None, False)
    query = str(propia).strip() if propia else (cfg.get("busquedas") or {}).get(post.tema) or cfg.get("busqueda")
    tendencias = post.tema not in (cfg.get("sin_tendencias") or [])
    return (True, query or None, tendencias)


# Canciones que no encajan con una inmobiliaria (cumpleaños, Navidad, fiesta, letras de amor…).
_MUSICA_DESCARTADA = re.compile(
    r"birthday|cumplea|christmas|navidad|xmas|holiday|santa|halloween|wedding|boda|love|amor|disco|party|fiesta|"
    r"la la|mariachi|bells|kids|baby|reggaet|trap|sexy|explicit|drunk|beer|vodka", re.I)


def music_ok(track: dict) -> bool:
    return not _MUSICA_DESCARTADA.search(f"{track.get('title') or ''} {track.get('display_artist') or ''}")


def pick_music(client, post: Post, brand: dict) -> tuple[str | None, str | None]:
    """Elige música autorizada de Instagram para un reel. Nunca falla: si algo va mal, el reel sale sin música."""
    activa, query, tendencias = music_query(post, brand)
    if not activa or not str(getattr(client, "host", "")).endswith("facebook.com"):
        return (None, None)
    fijas = [str(x) for x in (((brand.get("instagram") or {}).get("musica_reels") or {}).get("fijas") or {})
             .get(post.tema) or []] if not post.raw.get("musica") else []
    if fijas:
        elegida = fijas[int(hashlib.sha1(post.id.encode()).hexdigest(), 16) % len(fijas)]
        return (elegida, f"canción fija de {post.tema} ({elegida})")
    try:
        tracks = [t for t in (client.search_audio(query) if query else []) if music_ok(t)]
        if not tracks and tendencias:
            tracks = [t for t in client.search_audio(None) if music_ok(t)]
    except (InstagramError, requests.RequestException) as exc:
        print(f"Aviso: no se pudo buscar música ({exc}); el reel sale sin música.")
        return (None, None)
    if not tracks:
        return (None, None)
    # Elección estable por pieza entre las primeras opciones, para no repetir siempre la misma canción.
    track = tracks[int(hashlib.sha1(post.id.encode()).hexdigest(), 16) % min(len(tracks), 5)]
    nombre = " · ".join(x for x in (track.get("title"), track.get("display_artist")) if x)
    return (str(track["audio_id"]), nombre or str(track["audio_id"]))


def publish_post(settings: Settings, post: Post, hashtags: dict, *, client: InstagramClient | None = None,
                 dry_run: bool = False, http: Any = None, verify_urls: bool = True) -> tuple[str, str | None, str]:
    """Publica una pieza concreta. Devuelve (media_id, permalink, caption)."""
    caption = build_caption(post, settings.brand, hashtags)
    probs = caption_problems(caption)
    if probs:
        raise ValueError(f"[{post.id}] " + "; ".join(probs))
    urls = media_urls(post, settings.public_base_url)
    if verify_urls and not dry_run:
        missing = check_urls(urls, session=http)
        if missing:
            raise RuntimeError(
                "Instagram no podrá descargar estos archivos (¿está desplegada la web?):\n  - " + "\n  - ".join(missing)
            )
    if dry_run:
        return ("dry-run", None, caption)
    client = client or make_client(settings)
    if post.formato == "carrusel":
        res = client.publish_carousel(urls["images"], caption)
    elif post.formato == "imagen":
        res = client.publish_image(urls["images"][0], caption)
    elif post.formato == "reel":
        audio_id, musica = pick_music(client, post, settings.brand)
        if musica:
            print(f"Música del reel: {musica}")
        res = client.publish_reel(urls["video"], caption, urls.get("cover"), audio_id=audio_id)
        for aviso in getattr(client, "warnings", []):
            print(f"Aviso: {aviso}")
    elif post.formato == "historia":
        res = client.publish_story(urls["images"][0])
    else:  # pragma: no cover - validado antes
        raise ValueError(f"Formato desconocido: {post.formato}")
    return (res.media_id, res.permalink, caption)


def wait_for_slot(settings: Settings, now: datetime | None = None, max_minutes: int = 140) -> tuple[float, Slot] | None:
    """Segundos que faltan para la próxima franja, si empieza dentro de `max_minutes` y aún no está cubierta.

    GitHub no lanza el cron con puntualidad (a veces pasa dos horas sin lanzarlo). El publicador que llega
    antes de la hora espera dormido hasta la franja y así la pieza sale a su hora exacta.
    """
    schedule = settings.schedule
    now = (now or datetime.now(tz(schedule))).astimezone(tz(schedule))
    posts, _ = _load(settings)
    state = State.load(settings.state_file)
    published = state.published_ids()
    if open_slot(now, schedule, posts, published) is not None:
        return None
    slot = upcoming_slot(now, schedule, max_minutes, posts, published)
    if slot is None or state.slot_done(slot.key):
        return None
    return ((slot.start - now).total_seconds(), slot)


def publish_due(settings: Settings, now: datetime | None = None, *, dry_run: bool = False,
                client: InstagramClient | None = None, http: Any = None) -> Outcome:
    schedule = settings.schedule
    now = (now or datetime.now(tz(schedule))).astimezone(tz(schedule))
    posts, hashtags = _load(settings)
    state = State.load(settings.state_file)
    done = state.published_ids()
    slot: Slot | None = open_slot(now, schedule, posts, done)
    if slot is None:
        return Outcome("idle", f"{now:%Y-%m-%d %H:%M}: no hay ninguna franja abierta ahora.")
    if state.slot_done(slot.key):
        return Outcome("idle", f"La franja {slot.key} ya está cubierta.")
    # Saltamos piezas que han fallado demasiadas veces (quedan en state para revisarlas)
    blocked = {p.id for p in posts if state.recent_failures(p.id) >= MAX_FAILURES_PER_POST}
    if slot.post_id:   # día señalado: sale esa pieza y ninguna otra
        post = next((p for p in posts if p.id == slot.post_id and p.id not in blocked), None)
        if post is None:
            return Outcome("idle", f"La pieza del día señalado «{slot.post_id}» ha fallado demasiadas veces: revísala.")
    else:
        post = next_post(posts, done | blocked, slot.start.date(), slot.formats)
    if post is None:
        return Outcome("idle", "La cola está vacía o no hay piezas permitidas para hoy. Añade publicaciones en content/posts.yaml.")
    problems = preflight(settings, need_credentials=not dry_run, need_base_url=not dry_run)
    if problems:
        return Outcome("error", "No se puede publicar:\n  - " + "\n  - ".join(problems), post.id)
    if not dry_run:
        client, problema = _preparar(settings, client, http)
        if problema:
            return Outcome("error", problema, post.id)
    try:
        media_id, permalink, caption = publish_post(settings, post, hashtags, client=client, dry_run=dry_run, http=http)
    except (InstagramError, RuntimeError, ValueError) as exc:
        if not dry_run and not getattr(exc, "de_la_cuenta", False):
            state.record_failure(post.id, slot.key, str(exc), now)
            state.save()
        return Outcome("error", f"Error publicando {post.id}: {exc}", post.id)
    if dry_run:
        return Outcome("dry-run", f"[simulación] En la franja {slot.key} se publicaría «{post.id}»:\n\n{caption}", post.id)
    state.record(post.id, slot.key, media_id, permalink, post.formato, now)
    state.save()
    return Outcome("published", f"Publicado «{post.id}» en la franja {slot.key}: {permalink or media_id}", post.id, permalink)


def publish_now(settings: Settings, post_id: str, *, dry_run: bool = False, force: bool = False,
                client: InstagramClient | None = None, http: Any = None) -> Outcome:
    """Publica una pieza concreta ahora mismo (fuera de franja)."""
    posts, hashtags = _load(settings)
    post = next((p for p in posts if p.id == post_id), None)
    if post is None:
        return Outcome("error", f"No existe la pieza «{post_id}» en content/posts.yaml")
    state = State.load(settings.state_file)
    if state.is_published(post_id) and not force:
        return Outcome("skipped", f"«{post_id}» ya se publicó. Usa --force si quieres repetirla.", post_id)
    problems = preflight(settings, need_credentials=not dry_run, need_base_url=not dry_run)
    if problems:
        return Outcome("error", "No se puede publicar:\n  - " + "\n  - ".join(problems), post_id)
    now = datetime.now(tz(settings.schedule))
    if not dry_run:
        client, problema = _preparar(settings, client, http)
        if problema:
            return Outcome("error", problema, post_id)
    try:
        media_id, permalink, caption = publish_post(settings, post, hashtags, client=client, dry_run=dry_run, http=http)
    except (InstagramError, RuntimeError, ValueError) as exc:
        if not dry_run and not getattr(exc, "de_la_cuenta", False):
            state.record_failure(post_id, None, str(exc), now)
            state.save()
        return Outcome("error", f"Error publicando {post_id}: {exc}", post_id)
    if dry_run:
        return Outcome("dry-run", f"[simulación] Se publicaría «{post_id}»:\n\n{caption}", post_id)
    state.record(post_id, f"manual-{now:%Y-%m-%dT%H:%M}", media_id, permalink, post.formato, now)
    state.save()
    return Outcome("published", f"Publicado «{post_id}»: {permalink or media_id}", post_id, permalink)
