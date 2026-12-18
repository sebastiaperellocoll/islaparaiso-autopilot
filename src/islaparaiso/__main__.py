"""Línea de comandos de Isla Paraíso Autopilot.

Ejemplos:
  python -m islaparaiso check                       # valida configuración y contenidos
  python -m islaparaiso build                       # genera dist/ (web + página de enlaces + imágenes + reels)
  python -m islaparaiso build --site-only --sin-og  # solo la web, en un par de segundos
  python -m islaparaiso clips                       # descarga los vídeos de fondo de los reels
  python -m islaparaiso preview                     # cuadrícula del perfil + calendario
  python -m islaparaiso caption documentos-vender-casa
  python -m islaparaiso publish-due --dry-run       # simula la publicación de la franja actual
  python -m islaparaiso publish-due                 # publica si hay franja abierta
  python -m islaparaiso publish hola-isla-paraiso   # publica una pieza concreta ya
  python -m islaparaiso refresh-token               # renueva el token y lo guarda cifrado en state/
"""
from __future__ import annotations

import argparse
import sys
from datetime import date, datetime
from pathlib import Path

from .captions import build_caption, caption_problems
from .config import load_settings, load_yaml
from .content import THEMES, load_posts, validate_posts
from .links import bio_link, enlace
from .publisher import preflight, publish_due, publish_now, wait_for_slot
from .scheduler import tz
from .state import State


def _settings(args):
    return load_settings(Path(args.root) if args.root else None)


def avisos_legales(brand: dict) -> list[str]:
    """Datos que faltan y que conviene completar (no impiden publicar)."""
    e = brand.get("empresa", {})
    out = []
    if not (e.get("razon_social") and e.get("nif")):
        falta = " y ".join(k for k in ("empresa.razon_social", "empresa.nif") if not e.get(k.split(".")[1]))
        out.append(f"Falta {falta} en config/brand.yaml (aviso legal de la web y de la página de enlaces).")
    if not e.get("whatsapp_e164"):
        out.append("empresa.whatsapp_e164 está vacío: la página de enlaces usa correo y teléfono, sin WhatsApp.")
    return out


def cmd_check(args) -> int:
    s = _settings(args)
    from .clips import load_clips, validate_clips
    from .web import validar as validar_web

    posts = load_posts(s.content_file)
    hashtags = load_yaml(s.hashtags_file)
    catalog = load_clips(s)
    errors = validate_posts(posts, hashtags, clips=catalog, dibujos=s.dibujos()) + validate_clips(catalog) + validar_web(s)
    for p in posts:
        errors += [f"[{p.id}] {e}" for e in caption_problems(build_caption(p, s.brand, hashtags))]
    for key in ("venta", "alquiler", "contacto"):
        try:
            enlace(s.brand, key)
        except ValueError as exc:
            errors.append(str(exc))
    bio = str(s.brand.get("marca", {}).get("bio_instagram") or "")
    if len(bio) > 150:
        errors.append(f"La biografía tiene {len(bio)} caracteres (máximo 150)")
    warn = preflight(s, need_credentials=False) + avisos_legales(s.brand)
    estaticas = sum(p.formato in ("imagen", "carrusel") for p in posts)
    print(f"Publicaciones en la cola: {len(posts)} ({estaticas} estáticas y {len(posts) - estaticas} vídeos)")
    print("Por tema: " + ", ".join(f"{t} {sum(p.tema == t for p in posts)}" for t in s.brand.get("temas", {})))
    print(f"Ya publicadas: {len(State.load(s.state_file).published_ids())}")
    print(f"Enlace para la bio de Instagram: {bio_link(s.public_base_url)}")
    if warn:
        print("\nAvisos:")
        for w in warn:
            print(f"  ⚠ {w}")
    if errors:
        print("\nErrores:")
        for e in errors:
            print(f"  ✗ {e}")
        return 1
    print("\n✓ Contenido y configuración correctos.")
    return 0


def cmd_build(args) -> int:
    from .build import build_media, build_site

    s = _settings(args)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    cache = Path(args.cache) if args.cache else None
    print("Generando la web y la página de enlaces…")
    build_site(s, out, og=not args.sin_og, cache_dir=cache)
    if not args.site_only:
        print("Generando piezas…")
        res = build_media(s, out, only=args.only, limit=args.limit, make_video=not args.no_video,
                          cache_dir=cache)
        print(f"✓ {res['posts']} piezas en {out / 'media'}")
        for n in res.get("notes") or []:
            print(f"  · {n}")
        for w in res["warnings"]:
            print(f"  ⚠ {w}")
        if res["warnings"] and args.strict:
            return 1
    print(f"✓ Web en {out / 'index.html'} y página de enlaces en {out / 'enlaces' / 'index.html'}")
    return 0


def cmd_clips(args) -> int:
    """Descarga los vídeos de stock que usan los reels (y opcionalmente un muestrario para elegir)."""
    from .clips import clips_dir, contact_sheet, download_clips, load_clips, used_clip_ids, validate_clips

    s = _settings(args)
    catalog = load_clips(s)
    errors = validate_clips(catalog)
    for e in errors:
        print(f"  ✗ {e}")
    if args.ids:
        ids = args.ids
    elif args.todos:
        ids = list(catalog)
    else:
        ids = used_clip_ids(load_posts(s.content_file))
    if not ids:
        print("Ningún reel usa vídeos de fondo todavía.")
        return 1 if errors else 0
    print(f"Vídeos de fondo ({len(ids)}) → {clips_dir(s)}")
    res = download_clips(s, ids)
    for cid, msg in res["ok"]:
        print(f"  ✓ {cid}: {msg}")
    for cid, msg in res["failed"]:
        print(f"  ⚠ {cid}: {msg} (esas diapositivas saldrán con el fondo de marca)")
    if args.muestrario:
        sheet = contact_sheet(s, Path(args.muestrario), ids)
        print(f"✓ Muestrario: {sheet}" if sheet else "  (no hay clips descargados para el muestrario)")
    if errors or (args.estricto and res["failed"]):
        return 1
    return 0


def cmd_fotos(args) -> int:
    """Guarda un fotograma de cada clip descargado, para elegir las fotos de la web."""
    from .clips import fotos

    hechas = fotos(_settings(args), Path(args.out), args.ids or None)
    print(f"✓ {len(hechas)} fotos en {args.out}")
    return 0


def cmd_avisar_buscadores(args) -> int:
    """Manda a Bing y compañía las páginas cambiadas (IndexNow). Con github.io no hace nada."""
    from .articulos import hoy_mallorca
    from .buscadores import avisar

    print(avisar(Path(args.out), _settings(args).public_base_url, hoy_mallorca(), args.dias))
    return 0


def cmd_preview(args) -> int:
    from .preview import calendar_rows, grid_preview, write_calendar

    s = _settings(args)
    posts = load_posts(s.content_file)
    state = State.load(s.state_file)
    start = date.fromisoformat(args.start) if args.start else datetime.now(tz(s.schedule)).date()
    rows = calendar_rows(posts, state.published_ids(), start, s.schedule, days=args.days)
    out_dir = Path(args.out)
    write_calendar(rows, out_dir / "calendario.csv")
    order = {r["id"]: i for i, r in enumerate(rows)}
    ordered = sorted([p for p in posts if p.id in order], key=lambda p: order[p.id])
    media = Path(args.media)
    if media.exists():
        grid_preview(media, ordered, out_dir / "perfil-preview.jpg", rows=args.rows)
        print(f"✓ Vista previa del perfil: {out_dir / 'perfil-preview.jpg'}")
    print(f"✓ Calendario ({len(rows)} publicaciones): {out_dir / 'calendario.csv'}")
    for r in rows[: args.show]:
        print(f"  {r['fecha']} {r['dia'][:3]} {r['hora']}  {r['formato']:<8} {r['tema']:<11} {r['id']}")
    return 0


def cmd_caption(args) -> int:
    s = _settings(args)
    posts = {p.id: p for p in load_posts(s.content_file)}
    if args.post_id not in posts:
        print(f"No existe «{args.post_id}»", file=sys.stderr)
        return 1
    cap = build_caption(posts[args.post_id], s.brand, load_yaml(s.hashtags_file))
    print(cap)
    print(f"\n— {len(cap)} caracteres")
    return 0


def _print_outcome(o) -> int:
    print(o.message)
    if o.status == "error":
        return 1
    return 0


def cmd_publish_due(args) -> int:
    s = _settings(args)
    now = datetime.fromisoformat(args.now).replace(tzinfo=tz(s.schedule)) if args.now else None
    return _print_outcome(publish_due(s, now=now, dry_run=args.dry_run))


def cmd_esperar_franja(args) -> int:
    import time

    s = _settings(args)
    res = wait_for_slot(s, max_minutes=args.max_minutos)
    if res is None:
        print("No hay ninguna franja pendiente que empiece pronto: no hace falta esperar.")
        return 0
    seconds, slot = res
    print(f"La franja {slot.key} empieza dentro de {seconds / 60:.0f} minutos: espero para publicar a su hora.",
          flush=True)
    time.sleep(max(0.0, seconds) + 5)
    return 0


def cmd_publish(args) -> int:
    s = _settings(args)
    return _print_outcome(publish_now(s, args.post_id, dry_run=args.dry_run, force=args.force))


def cmd_refresh_token(args) -> int:
    from . import tokenstore
    from .instagram import InstagramError, refresh_instagram_token

    s = _settings(args)
    secret = s.get_env("IG_ACCESS_TOKEN")
    if not secret:
        print("Falta el secreto IG_ACCESS_TOKEN", file=sys.stderr)
        return 1
    from .instagram import is_system_token

    if is_system_token(secret):
        print("El token es de usuario del sistema de Meta (Unified Login): no caduca y no hace falta renovarlo.")
        return 0
    try:
        data = refresh_instagram_token(tokenstore.current_token(s))
    except InstagramError as exc:
        # Instagram solo renueva tokens con más de 24 h: si es nuevo, se renovará en la próxima pasada.
        print(f"⚠ No se ha renovado esta vez: {exc}")
        return 0 if args.tolerante else 1
    tokenstore.save(s.root, secret, data["access_token"], data.get("expires_in"))
    days = int(data.get("expires_in", 0)) // 86400
    print(f"✓ Token renovado: válido ~{days} días. Guardado cifrado en {tokenstore.TOKEN_FILE}.")
    return 0


def cmd_musica(args) -> int:
    """Muestra la música que se pondría a los reels (solo lectura: no publica nada)."""
    from .instagram import InstagramError
    from .publisher import make_client, music_ok, music_query

    s = _settings(args)
    client = make_client(s)
    if not client.host.endswith("facebook.com"):
        print("La música para reels solo está disponible con un token de graph.facebook.com («EAA…»).")
        return 0
    from .content import Post

    if args.buscar:   # una o varias búsquedas separadas por comas
        tareas = [(f"«{q.strip()}»", q.strip(), False) for q in args.buscar.split(",") if q.strip()]
    else:
        tareas = []
        for tema in ([args.tema] if args.tema else list(s.brand.get("temas", {}))):
            _, query, tendencias = music_query(Post(id="prueba", titulo="", tema=tema, formato="reel",
                                                    slides=[], gancho="", cuerpo=""), s.brand)
            tareas.append((tema, query, tendencias))
    for tema, query, tendencias in tareas:
        try:
            tracks = client.search_audio(query) if query else []
            origen = f"búsqueda «{query}»"
            if not tracks and tendencias:
                tracks, origen = client.search_audio(None), "en tendencia"
        except InstagramError as exc:
            print(f"✗ {tema}: la API de audio respondió con un error: {exc}")
            return 1
        validas = [t for t in tracks if music_ok(t)]
        print(f"{tema} ({origen}): {len(tracks)} canciones, {len(validas)} válidas para la marca")
        for t in validas[:args.n]:
            dur = int(t.get("duration_in_ms") or 0) // 1000
            print(f"  · {t.get('title')} — {t.get('display_artist') or t.get('ig_username') or ''} ({dur} s) · id {t.get('audio_id')}")
    return 0


def revisar_perfil(perfil: dict, s) -> list[str]:
    """Qué le falta al perfil de Instagram: los textos de las publicaciones dicen «enlace en la bio»."""
    from .links import bio_link

    if not perfil:
        return []
    bueno = bio_link(s.brand["publicacion"]["url_base"])
    limpio = lambda u: (u or "").split("?")[0].split("//")[-1].removeprefix("www.").rstrip("/")
    web = perfil.get("website")
    lineas = [f"Perfil: {perfil.get('name') or 'sin nombre'} · {perfil.get('followers_count', 0)} seguidores · "
              f"{perfil.get('media_count', 0)} publicaciones"]
    if limpio(web) == limpio(bueno):
        lineas.append(f"✓ Enlace de la bio: {web}")
    else:
        lineas.append(f"⚠ Enlace de la bio: {web or 'no hay ninguno'}. Tendría que ser {bueno}")
    lineas.append(f"✓ Bio: {perfil['biography']}" if perfil.get("biography")
                  else f"⚠ La bio está vacía. Propuesta: {s.brand['marca']['bio_instagram']}")
    if not perfil.get("profile_picture_url"):
        lineas.append("⚠ Falta la foto de perfil: assets/avatar-instagram.png")
    return lineas


def cmd_cuenta(args) -> int:
    """Comprueba el token y muestra el IG_USER_ID y el uso del límite de publicación."""
    from .instagram import InstagramError
    from .publisher import make_client

    from . import tokenstore

    s = _settings(args)
    try:
        client = make_client(s)
        info = client.whoami()
        print(f"✓ Token válido para @{info.get('username')} (id {info.get('id')}) · {client.host}")
        from .instagram import is_system_token
        if is_system_token(client.token):
            print("  Token de usuario del sistema (Unified Login): no caduca.")
        fechas = tokenstore.info(s.root)
        if fechas.get("caduca"):
            print(f"  Última renovación automática: {fechas['renovado']} · caduca: {fechas['caduca']}")
        lim = client.publishing_limit()
        for item in lim.get("data", []):
            used = item.get("quota_usage")
            total = (item.get("config") or {}).get("quota_total")
            print(f"  Publicaciones por API en las últimas 24 h: {used} de {total}")
        for linea in revisar_perfil(client.perfil(), s):
            print("  " + linea)
    except InstagramError as exc:
        print(f"✗ {exc}")
        if exc.code == 190:
            print(f"  {tokenstore.describe_token(s.get_env('IG_ACCESS_TOKEN'))}")
        return 1
    return 0


def _fuera_del_repositorio(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError:
        return True
    return False


def cmd_medir(args) -> int:
    """Lo lanza el flujo «Medir Instagram». Solo escribe en el registro un resumen sin cifras."""
    import os

    from . import analitica
    from .instagram import InstagramError
    from .publisher import make_client

    s = _settings(args)
    secreto = s.get_env("IG_ACCESS_TOKEN")
    if not secreto:
        print("Todavía no hay token de Instagram (secreto IG_ACCESS_TOKEN): no se mide nada.")
        return 0
    para = (os.environ.get("ANALITICA_PARA") or "").strip()
    datos = analitica.cargar(s.root, secreto)
    if analitica.escribir_clave_publica(s.root, secreto):
        print("Clave pública del flujo guardada en state/analitica.pub (sirve para cifrar la lista de referencias).")
    publicadas = {str(p.get("media_id")): p["post_id"] for p in State.load(s.state_file).published if p.get("media_id")}
    try:
        client = make_client(s)
        resumen = analitica.medir(client, datos, s.root, publicadas, secreto, args.referencias)
    except InstagramError as exc:
        print(f"No se pudo medir: {exc}")
        return 1
    analitica.guardar(s.root, secreto, datos)
    print(f"Medido: {resumen}")
    if para:
        try:
            print(analitica.copia_cifrada(datos, para))
        except ValueError as exc:
            print(f"No se manda la copia: {exc}")
            return 1
    return 0


def cmd_analitica_descargar(args) -> int:
    from . import analitica

    s = _settings(args)
    salida = Path(args.salida)
    if not _fuera_del_repositorio(salida, s.root):
        print("Guarda los datos fuera del repositorio (es público): por ejemplo, --salida /tmp/analitica.json")
        return 1
    datos = analitica.descargar(salida, args.referencias)
    n_ref = len([r for r in datos.get("referencias", {}).values() if r.get("historial")])
    print(f"Datos descifrados en {salida}: {len(datos.get('propias', {}))} publicaciones propias, "
          f"{n_ref} cuentas de referencia. No los subas al repositorio.")
    return 0


def cmd_analitica_informe(args) -> int:
    import json

    from . import analitica

    s = _settings(args)
    datos = json.loads(Path(args.datos).read_text(encoding="utf-8"))
    crudo = load_yaml(s.content_file)
    items = crudo.get("publicaciones") if isinstance(crudo, dict) else crudo
    posts = {str(p.get("id")): p for p in (items or [])}
    print(analitica.informe(datos, posts, dias=args.dias))
    return 0


def cmd_referencias_cifrar(args) -> int:
    from . import analitica

    s = _settings(args)
    origen = Path(args.desde)
    if not _fuera_del_repositorio(origen, s.root):
        print("La lista sin cifrar no puede estar dentro del repositorio (es público). Muévela, p. ej., a /tmp.")
        return 1
    path, n = analitica.cifrar_referencias(s.root, load_yaml(origen) or {})
    print(f"Lista cifrada: {n} cuentas en {path.relative_to(s.root)}. Ya puedes borrar {origen}.")
    return 0


def cmd_probar_meta(args) -> int:
    """Comprueba que Meta descarga las piezas desde la web: crea un contenedor de prueba sin publicarlo."""
    from datetime import date

    from .instagram import InstagramError
    from .publisher import _load, make_client, media_urls
    from .scheduler import next_post
    from .state import State

    s = _settings(args)
    posts, _ = _load(s)
    if args.pieza:
        post = next((p for p in posts if p.id == args.pieza), None)
    else:
        post = next_post(posts, State.load(s.state_file).published_ids(), date.today(), None)
    if post is None:
        print("✗ No hay ninguna pieza que probar.")
        return 1
    urls = media_urls(post, s.public_base_url)
    url = (urls.get("images") or [urls.get("cover")])[0]
    try:
        client = make_client(s)
        cid = client.create_image(url, carousel_item=True)
        client.wait_ready(cid, timeout=180, interval=3)
    except InstagramError as exc:
        print(f"✗ Meta no pudo preparar {url}: {exc}")
        return 1
    print(f"✓ Meta descarga bien las piezas desde la web: {url}")
    print(f"  Contenedor de prueba {cid}: no se publica y Meta lo descarta solo.")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="islaparaiso", description="Isla Paraíso Autopilot: contenidos y publicación en Instagram")
    ap.add_argument("--root", help="carpeta del proyecto (por defecto, la del repositorio)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("check", help="valida configuración y contenidos")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("build", help="genera dist/: página de enlaces + imágenes + reels")
    p.add_argument("--out", default="dist")
    p.add_argument("--only", nargs="*", help="solo estas piezas (ids)")
    p.add_argument("--limit", type=int)
    p.add_argument("--no-video", action="store_true", help="no generar los MP4 de los reels")
    p.add_argument("--site-only", action="store_true", help="solo la web y la página de enlaces, sin piezas")
    p.add_argument("--sin-og", action="store_true", help="sin las imágenes para compartir (más rápido)")
    p.add_argument("--cache", help="carpeta de caché para no volver a renderizar lo que no cambia")
    p.add_argument("--strict", action="store_true", help="falla si algún texto no cabe")
    p.set_defaults(func=cmd_build)

    p = sub.add_parser("clips", help="descarga los vídeos de stock de los reels (content/clips.yaml)")
    p.add_argument("ids", nargs="*", help="solo estos clips (por defecto, los que usan los reels)")
    p.add_argument("--todos", action="store_true", help="todo el catálogo, se use o no")
    p.add_argument("--muestrario", help="guarda una hoja con un fotograma de cada clip (JPEG)")
    p.add_argument("--estricto", action="store_true", help="falla si alguno no se puede descargar")
    p.set_defaults(func=cmd_clips)

    p = sub.add_parser("fotos", help="guarda un fotograma de cada clip descargado (fotos para la web)")
    p.add_argument("ids", nargs="*")
    p.add_argument("--out", default="build/fotos")
    p.set_defaults(func=cmd_fotos)

    p = sub.add_parser("preview", help="cuadrícula del perfil y calendario proyectado")
    p.add_argument("--start", help="fecha de inicio AAAA-MM-DD (por defecto, hoy)")
    p.add_argument("--days", type=int, default=120)
    p.add_argument("--rows", type=int, default=4)
    p.add_argument("--show", type=int, default=20)
    p.add_argument("--media", default="dist/media")
    p.add_argument("--out", default="build")
    p.set_defaults(func=cmd_preview)

    p = sub.add_parser("caption", help="muestra el texto de una pieza")
    p.add_argument("post_id")
    p.set_defaults(func=cmd_caption)

    p = sub.add_parser("publish-due", help="publica la pieza de la franja abierta (si la hay)")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--now", help="simular otra hora: AAAA-MM-DDTHH:MM (hora de Mallorca)")
    p.set_defaults(func=cmd_publish_due)

    p = sub.add_parser("musica", help="muestra la música que se pondría a los reels (solo lectura)")
    p.add_argument("--tema", choices=list(THEMES))
    p.add_argument("--buscar", help="busca otra palabra en lugar de la configurada")
    p.add_argument("--n", type=int, default=8, help="cuántas canciones mostrar")
    p.set_defaults(func=cmd_musica)

    p = sub.add_parser("esperar-franja", help="si la próxima franja empieza pronto, espera a su hora exacta")
    p.add_argument("--max-minutos", type=int, default=140)
    p.set_defaults(func=cmd_esperar_franja)

    p = sub.add_parser("avisar-buscadores", help="avisa a Bing de las páginas nuevas o cambiadas (solo con dominio propio)")
    p.add_argument("out", nargs="?", default="dist")
    p.add_argument("--dias", type=int, default=2)
    p.set_defaults(func=cmd_avisar_buscadores)

    p = sub.add_parser("publish", help="publica una pieza concreta ahora")
    p.add_argument("post_id")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--force", action="store_true", help="publicar aunque ya se hubiera publicado")
    p.set_defaults(func=cmd_publish)

    p = sub.add_parser("refresh-token", help="renueva el token de Instagram y lo guarda cifrado en state/")
    p.add_argument("--tolerante", action="store_true", help="no fallar si Instagram aún no deja renovarlo (token < 24 h)")
    p.set_defaults(func=cmd_refresh_token)

    p = sub.add_parser("cuenta", help="comprueba el token, muestra tu IG_USER_ID y el límite de publicación")
    p.set_defaults(func=cmd_cuenta)

    p = sub.add_parser("probar-meta", help="comprueba que Meta descarga las piezas de la web (sin publicar nada)")
    p.add_argument("pieza", nargs="?", default=None, help="id de la pieza (por defecto, la siguiente de la cola)")
    p.set_defaults(func=cmd_probar_meta)

    p = sub.add_parser("medir", help="mide la cuenta, nuestras publicaciones y las de referencia (lo usa el flujo «Medir Instagram»)")
    p.add_argument("--referencias", choices=["auto", "si", "no"], default="auto",
                   help="cuentas de referencia: auto = una vez por semana")
    p.set_defaults(func=cmd_medir)

    p = sub.add_parser("analitica-descargar", help="lanza «Medir Instagram» y descifra aquí una copia de los datos")
    p.add_argument("--salida", default="/tmp/analitica.json", help="archivo (fuera del repositorio)")
    p.add_argument("--referencias", choices=["auto", "si", "no"], default="auto")
    p.set_defaults(func=cmd_analitica_descargar)

    p = sub.add_parser("analitica-informe", help="informe de texto a partir de los datos descifrados")
    p.add_argument("--datos", default="/tmp/analitica.json")
    p.add_argument("--dias", type=int, default=28)
    p.set_defaults(func=cmd_analitica_informe)

    p = sub.add_parser("referencias-cifrar", help="cifra la lista de cuentas de referencia para el flujo")
    p.add_argument("--desde", required=True, help="YAML con «cuentas: [{usuario, grupo, nota}]», fuera del repositorio")
    p.set_defaults(func=cmd_referencias_cifrar)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
