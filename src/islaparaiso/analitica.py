"""Medición de Instagram: cómo van nuestras publicaciones y qué funciona en el sector.

Qué se mide (flujo «Medir Instagram», cada noche)
  • La cuenta: seguidores y, si el token lo permite, alcance, visitas al perfil y clics en el enlace.
  • Nuestras publicaciones de los últimos 60 días: me gusta y comentarios y, si el token lo permite,
    alcance, visualizaciones, guardados y compartidos. Se cruzan con state/published.json para saber
    qué pieza de content/posts.yaml es cada una.
  • Las cuentas de referencia del sector, una vez por semana, con la API oficial (Business Discovery):
    seguidores y sus últimas publicaciones con me gusta, comentarios y visualizaciones. Solo datos
    públicos. Sirve para ver formatos, temas y frecuencias que funcionan; nunca para copiar textos ni
    imágenes. La lista está cifrada en config/referencias.enc: solo la abre este flujo.

Dónde se guarda
  En state/analitica.enc, cifrado con AES-256-GCM y una clave que sale del secreto IG_ACCESS_TOKEN,
  igual que state/ig-token.enc. El repositorio es público y estos números son del negocio: sin el
  secreto, el archivo no se puede leer. Si se cambia el token, el historial anterior ya no se puede
  abrir y se empieza de cero (y la lista de cuentas de referencia hay que cifrarla otra vez).

Cómo se lee
  Quien tiene acceso de escritura al repositorio lanza «Medir Instagram» con una clave pública de un
  solo uso (`python -m islaparaiso analitica-descargar` lo hace todo). El flujo deja en su registro una
  copia cifrada para esa clave, y solo la clave privada, que no sale del ordenador que la pidió, la abre.
"""
from __future__ import annotations

import base64
import gzip
import json
import os
import re
import statistics
import subprocess
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ARCHIVO = Path("state") / "analitica.enc"
REFERENCIAS = Path("config") / "referencias.enc"
CLAVE_PUBLICA = Path("state") / "analitica.pub"
FLUJO = "medir-instagram.yml"
_AAD = b"islaparaiso-analitica-v1"
_AAD_COPIA = b"islaparaiso-analitica-copia-v1"
_INFO_REFERENCIAS = b"islaparaiso-analitica-referencias-v1"
INICIO = "-----INICIO ANALITICA-----"
FIN = "-----FIN ANALITICA-----"

DIAS_PROPIAS = 60            # publicaciones nuestras que se siguen midiendo
DIAS_GUARDADAS = 180         # se olvidan las más antiguas
MEDIA_REFERENCIA = 25        # publicaciones que se piden de cada cuenta de referencia
MAX_MEDIA_REFERENCIA = 60    # y cuántas se guardan como mucho
REFERENCIAS_CADA_DIAS = 6    # las cuentas de referencia se miden una vez por semana
SEGUIMIENTO_MAX = 10         # mediciones guardadas de cada publicación nuestra (evolución)

METRICAS_REELS = ["views", "reach", "saved", "shares", "total_interactions",
                  "ig_reels_avg_watch_time", "ig_reels_video_view_total_time"]
METRICAS_FEED = ["views", "reach", "saved", "shares", "total_interactions", "profile_visits", "follows"]
METRICAS_CUENTA = ["reach", "views", "profile_views", "website_clicks", "accounts_engaged", "total_interactions"]

_USUARIO = re.compile(r"[A-Za-z0-9._]{1,30}")

# Publicaciones dirigidas a propietarios (captación) y anuncios de casas, en los cuatro idiomas.
_CAPTACION = re.compile(
    r"quieres vender|quieras vender|vender tu (casa|piso|vivienda|propiedad|finca)|vende tu (casa|piso|vivienda)|"
    r"valoraci[oó]n|tasaci[oó]n|cu[aá]nto vale (tu|mi)|propietari[oa]s?\b|buscamos (casas|viviendas|pisos|propiedades|fincas)|"
    r"want to sell|thinking of selling|sell(ing)? your (home|house|property|villa|finca)|valuation|appraisal|"
    r"what.?s your (home|house|property) worth|homeowners?\b|property owners?\b|"
    r"verkaufen sie|immobilie verkaufen|ihre immobilie|bewertung|eigent[üu]mer|"
    r"vols vendre|vendre (la teva|el teu)|valoraci[oó] gratu[iï]ta|propietaris", re.I)
_ANUNCIO = re.compile(
    r"for sale|se vende|en venta|zu verkaufen|in venda|\bref\.?\s*\d|price on request|precio|\bprice\b|\bpreis\b|"
    r"\d[\d.,\s]*(€|eur\b)|€\s?\d|\bm²|\bm2\b|bedrooms?|dormitorios|habitaciones|schlafzimmer|plot|parcela|"
    r"just listed|new listing|exclusive listing|nueva exclusiva|exclusiva", re.I)


# ── Fechas ────────────────────────────────────────────────
def _ahora(ahora: datetime | None = None) -> datetime:
    return (ahora or datetime.now(timezone.utc)).astimezone(timezone.utc)


def _fecha(texto: str | None) -> datetime | None:
    if not texto:
        return None
    try:  # Meta da «2026-12-18T13:00:42+0000»
        return datetime.strptime(texto, "%Y-%m-%dT%H:%M:%S%z").astimezone(timezone.utc)
    except ValueError:
        try:
            d = datetime.fromisoformat(texto)
            return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)
        except ValueError:
            return None


def _iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).isoformat(timespec="seconds")


# ── Guardar y abrir (cifrado) ─────────────────────────────
def vacio() -> dict:
    return {"version": 1, "cuenta": {"historial": []}, "propias": {}, "referencias": {},
            "referencias_medidas": None, "avisos": [], "actualizado": None}


def _clave(secreto: str) -> bytes:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF

    return HKDF(algorithm=hashes.SHA256(), length=32, salt=b"islaparaiso-autopilot", info=_AAD).derive(
        secreto.encode("utf-8"))


def cargar(root: Path, secreto: str) -> dict:
    """Historial guardado; vacío si no hay o si no se puede abrir con este secreto."""
    path = Path(root) / ARCHIVO
    if not secreto or not path.exists():
        return vacio()
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM

        blob = json.loads(path.read_text(encoding="utf-8"))
        crudo = AESGCM(_clave(secreto)).decrypt(base64.b64decode(blob["nonce"]), base64.b64decode(blob["datos"]), _AAD)
        datos = json.loads(gzip.decompress(crudo))
        datos.setdefault("avisos", [])
        return datos
    except Exception:
        datos = vacio()
        datos["avisos"].append("No se pudo abrir el historial anterior (¿token nuevo?): se empieza de cero.")
        return datos


def guardar(root: Path, secreto: str, datos: dict, ahora: datetime | None = None) -> Path:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    if not secreto:
        raise ValueError("Falta IG_ACCESS_TOKEN: sin él no se puede cifrar el historial")
    crudo = gzip.compress(json.dumps(datos, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), mtime=0)
    nonce = os.urandom(12)
    blob = {"version": 1, "actualizado": _iso(_ahora(ahora)),
            "nonce": base64.b64encode(nonce).decode("ascii"),
            "datos": base64.b64encode(AESGCM(_clave(secreto)).encrypt(nonce, crudo, _AAD)).decode("ascii")}
    path = Path(root) / ARCHIVO
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(blob, indent=1) + "\n", encoding="utf-8")
    return path


# ── Copia cifrada para quien la pide ──────────────────────
def nueva_clave() -> tuple[str, str]:
    """(privada, pública) en base64. La privada no sale del ordenador que pide los datos."""
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
    from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat

    k = X25519PrivateKey.generate()
    priv = k.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    pub = k.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return base64.b64encode(priv).decode("ascii"), base64.b64encode(pub).decode("ascii")


def _clave_copia(compartido: bytes, efimera: bytes, destino: bytes) -> bytes:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF

    return HKDF(algorithm=hashes.SHA256(), length=32, salt=efimera + destino, info=_AAD_COPIA).derive(compartido)


def copia_cifrada(datos: dict, publica_b64: str) -> str:
    """Bloque de texto, cifrado para esa clave pública, para escribirlo en el registro del flujo."""
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

    destino = base64.b64decode(publica_b64.strip(), validate=True)
    if len(destino) != 32:
        raise ValueError("La clave pública no es válida (tienen que ser 32 bytes en base64)")
    efimera = X25519PrivateKey.generate()
    pub = efimera.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    clave = _clave_copia(efimera.exchange(X25519PublicKey.from_public_bytes(destino)), pub, destino)
    nonce = os.urandom(12)
    crudo = gzip.compress(json.dumps(datos, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), mtime=0)
    blob = base64.b64encode(pub + nonce + AESGCM(clave).encrypt(nonce, crudo, _AAD_COPIA)).decode("ascii")
    return "\n".join([INICIO, *(blob[i:i + 100] for i in range(0, len(blob), 100)), FIN])


def abrir_copia(registro: str, privada_b64: str) -> dict:
    """Saca el bloque del registro del flujo (con o sin los prefijos de GitHub) y lo descifra."""
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

    trozos: list[str] | None = None
    for linea in registro.splitlines():
        if INICIO in linea:
            trozos = []
        elif FIN in linea and trozos is not None:
            break
        elif trozos is not None:
            trozo = linea.rstrip().rsplit(" ", 1)[-1].split("\t")[-1]
            if trozo:
                trozos.append(trozo)
    if not trozos:
        raise ValueError("No hay ninguna copia cifrada en ese registro")
    blob = base64.b64decode("".join(trozos))
    pub, nonce, cifrado = blob[:32], blob[32:44], blob[44:]
    privada = X25519PrivateKey.from_private_bytes(base64.b64decode(privada_b64))
    destino = privada.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    clave = _clave_copia(privada.exchange(X25519PublicKey.from_public_bytes(pub)), pub, destino)
    return json.loads(gzip.decompress(AESGCM(clave).decrypt(nonce, cifrado, _AAD_COPIA)))


# ── Cuentas de referencia (lista cifrada para el flujo) ──
def _privada_flujo(secreto: str):
    """Clave del flujo, sacada del secreto: solo quien tiene IG_ACCESS_TOKEN puede abrir la lista."""
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF

    crudo = HKDF(algorithm=hashes.SHA256(), length=32, salt=b"islaparaiso-autopilot", info=_INFO_REFERENCIAS).derive(
        secreto.encode("utf-8"))
    return X25519PrivateKey.from_private_bytes(crudo)


def clave_publica(secreto: str) -> str:
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

    return base64.b64encode(_privada_flujo(secreto).public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)).decode("ascii")


def escribir_clave_publica(root: Path, secreto: str) -> bool:
    """Deja en state/analitica.pub la clave con la que se cifra la lista (es pública: solo sirve para cifrar)."""
    path = Path(root) / CLAVE_PUBLICA
    nueva = clave_publica(secreto) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") == nueva:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(nueva, encoding="utf-8")
    return True


def validar_referencias(datos: dict) -> list[dict]:
    out, vistos = [], set()
    for c in (datos or {}).get("cuentas") or []:
        u = str((c or {}).get("usuario") or "").strip().lstrip("@").lower()
        if not _USUARIO.fullmatch(u):
            raise ValueError(f"Usuario no válido en la lista de referencias: {u!r}")
        if u in vistos:
            raise ValueError(f"{u} está repetido en la lista de referencias")
        vistos.add(u)
        out.append({"usuario": u, "grupo": str(c.get("grupo") or "otro")[:20], "nota": str(c.get("nota") or "")[:200]})
    return out


def cifrar_referencias(root: Path, datos: dict) -> tuple[Path, int]:
    """Cifra la lista para el flujo con la clave pública de state/analitica.pub."""
    cuentas = validar_referencias(datos)
    pub = Path(root) / CLAVE_PUBLICA
    if not pub.exists():
        raise FileNotFoundError("Falta state/analitica.pub: lanza antes una vez «Medir Instagram» para que la cree")
    texto = ("# Cuentas de referencia del sector, cifradas: solo las abre el flujo «Medir Instagram».\n"
             "# Para cambiarlas: python -m islaparaiso referencias-cifrar --desde LISTA.yaml (ver README).\n"
             + copia_cifrada({"cuentas": cuentas}, pub.read_text(encoding="utf-8").strip()) + "\n")
    path = Path(root) / REFERENCIAS
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(texto, encoding="utf-8")
    return path, len(cuentas)


def cargar_referencias(root: Path, secreto: str) -> list[dict]:
    """Lista de cuentas de referencia; [] si no hay. Error si no se puede abrir con este secreto."""
    from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat

    path = Path(root) / REFERENCIAS
    if not path.exists() or not secreto:
        return []
    privada = _privada_flujo(secreto).private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    return validar_referencias(abrir_copia(path.read_text(encoding="utf-8"), base64.b64encode(privada).decode("ascii")))


# ── Medir ─────────────────────────────────────────────────
def _valor(d: dict) -> Any:
    if isinstance(d.get("total_value"), dict):
        return d["total_value"].get("value")
    vals = d.get("values") or []
    return vals[-1].get("value") if vals else None


def _corto(exc: Exception, n: int = 200) -> str:
    return str(exc).split(" → ")[0][:n]


def _sin_permiso(exc: Exception) -> bool:
    msg = str(exc).lower()
    return getattr(exc, "code", None) in (10, 200) or "permission" in msg or "permiso" in msg


def _filas(r: dict) -> dict:
    return {d["name"]: _valor(d) for d in r.get("data", []) if d.get("name")}


def _insights_publicacion(client, media_id: str, producto: str | None, estado: dict) -> dict:
    """Estadísticas de una publicación. Meta no acepta las mismas métricas para todo: la primera vez que
    falla una lista, se prueba métrica a métrica y se recuerda cuáles valen para ese tipo de publicación."""
    from .instagram import InstagramError

    if estado.get("sin_permiso"):
        return {}
    validas = estado.setdefault("validas", {})
    clave = producto or "FEED"
    lista = validas.get(clave, METRICAS_REELS if producto == "REELS" else METRICAS_FEED)
    if not lista:
        return {}
    try:
        r = client.media_insights(media_id, lista)
        validas[clave] = lista
        return _filas(r)
    except InstagramError as exc:
        if _sin_permiso(exc):
            estado["sin_permiso"] = _corto(exc, 240)
            return {}
        if clave in validas:      # la lista ya era buena: esta publicación es la que no tiene datos
            return {}
    out, buenas = {}, []
    for m in lista:
        try:
            out.update(_filas(client.media_insights(media_id, [m])))
            buenas.append(m)
        except InstagramError as exc:
            if _sin_permiso(exc):
                estado["sin_permiso"] = _corto(exc, 240)
                return {}
    validas[clave] = buenas
    return out


def _anotar(historial: list[dict], fila: dict, maximo: int = 400) -> None:
    historial[:] = [f for f in historial if f.get("fecha") != fila["fecha"]] + [fila]
    historial.sort(key=lambda f: f["fecha"])
    del historial[:-maximo]


def medir_cuenta(client, datos: dict, ahora: datetime) -> None:
    from .instagram import InstagramError

    info = client.account_basic()
    fila = {"fecha": ahora.date().isoformat(), "seguidores": info.get("followers_count"),
            "siguiendo": info.get("follows_count"), "publicaciones": info.get("media_count")}
    hasta = int(datetime(ahora.year, ahora.month, ahora.day, tzinfo=timezone.utc).timestamp())
    metricas: dict = {}
    try:  # el día anterior entero
        metricas = _filas(client.account_insights(METRICAS_CUENTA, hasta - 86400, hasta))
    except InstagramError as exc:
        error = exc
        if not _sin_permiso(exc):
            for m in METRICAS_CUENTA:
                try:
                    metricas.update(_filas(client.account_insights([m], hasta - 86400, hasta)))
                except InstagramError as exc2:
                    error = exc2
                    if _sin_permiso(exc2):
                        break
        if not metricas:
            datos["avisos"].append(f"Métricas de la cuenta no disponibles: {_corto(error)}")
    fila.update(metricas)
    datos["cuenta"]["usuario"] = info.get("username")
    _anotar(datos["cuenta"]["historial"], fila)


def medir_propias(client, datos: dict, publicadas: dict[str, str], ahora: datetime) -> int:
    estado: dict = {}
    n = 0
    for m in client.my_media(limit=50):
        cuando = _fecha(m.get("timestamp"))
        if not cuando or ahora - cuando > timedelta(days=DIAS_PROPIAS):
            continue
        reg = datos["propias"].setdefault(str(m["id"]), {})
        reg.update({"post_id": publicadas.get(str(m["id"])) or reg.get("post_id"), "fecha": _iso(cuando),
                    "tipo": m.get("media_type"), "producto": m.get("media_product_type"),
                    "enlace": m.get("permalink"), "texto": (m.get("caption") or "")[:200],
                    "me_gusta": m.get("like_count"), "comentarios": m.get("comments_count")})
        metricas = _insights_publicacion(client, str(m["id"]), m.get("media_product_type"), estado)
        if metricas:
            reg["metricas"] = metricas
        horas = round((ahora - cuando).total_seconds() / 3600)
        punto = {"horas": horas, "me_gusta": m.get("like_count"), "comentarios": m.get("comments_count"),
                 **{k: metricas.get(k) for k in ("reach", "views", "saved", "shares") if k in metricas}}
        seg = reg.setdefault("seguimiento", [])
        if len(seg) < SEGUIMIENTO_MAX or horas - seg[-1]["horas"] >= 24 * 7:
            seg.append(punto)
        else:
            seg[-1] = punto
        reg["medido"] = _iso(ahora)
        n += 1
    if estado.get("sin_permiso"):
        datos["avisos"].append("Sin permiso para las estadísticas de las publicaciones (instagram_manage_insights): "
                               "solo se guardan me gusta y comentarios. " + estado["sin_permiso"])
    limite = ahora - timedelta(days=DIAS_GUARDADAS)
    datos["propias"] = {k: v for k, v in datos["propias"].items() if (_fecha(v.get("fecha")) or ahora) >= limite}
    return n


def medir_referencias(client, datos: dict, cuentas: list[dict], ahora: datetime) -> tuple[int, int]:
    from .instagram import InstagramError

    hoy = ahora.date().isoformat()
    refs = datos["referencias"]
    for u in list(refs):                      # las que se han quitado de la lista
        if u not in {c["usuario"] for c in cuentas}:
            del refs[u]
    bien = 0
    for c in cuentas:
        ref = refs.setdefault(c["usuario"], {})
        ref["grupo"] = c["grupo"]
        try:
            bd = client.business_discovery(c["usuario"], MEDIA_REFERENCIA)
        except InstagramError as exc:
            ref["error"] = _corto(exc, 300)
            ref["error_fecha"] = hoy
            if _sin_permiso(exc) and not bien:
                datos["avisos"].append(f"Business Discovery sin permiso: {_corto(exc, 240)}")
                break
            continue
        bien += 1
        ref.pop("error", None)
        ref.pop("error_fecha", None)
        ref.update({"nombre": bd.get("name"), "web": bd.get("website"), "bio": (bd.get("biography") or "")[:200]})
        _anotar(ref.setdefault("historial", []), {"fecha": hoy, "seguidores": bd.get("followers_count"),
                                                  "publicaciones": bd.get("media_count")}, maximo=120)
        media = ref.setdefault("media", {})
        for m in (bd.get("media") or {}).get("data", []):
            reg = media.setdefault(str(m["id"]), {"visto": hoy})
            reg.update({"fecha": m.get("timestamp"), "tipo": m.get("media_type"), "producto": m.get("media_product_type"),
                        "enlace": m.get("permalink"), "texto": (m.get("caption") or "")[:300],
                        "me_gusta": m.get("like_count"), "comentarios": m.get("comments_count"),
                        "vistas": m.get("view_count")})
        limite = ahora - timedelta(days=DIAS_GUARDADAS)
        orden = sorted(((k, v) for k, v in media.items() if (_fecha(v.get("fecha")) or ahora) >= limite),
                       key=lambda kv: kv[1].get("fecha") or "", reverse=True)[:MAX_MEDIA_REFERENCIA]
        ref["media"] = dict(orden)
    datos["referencias_medidas"] = _iso(ahora)
    return bien, len(cuentas)


def toca_referencias(datos: dict, ahora: datetime) -> bool:
    ultima = _fecha(datos.get("referencias_medidas"))
    return ultima is None or ahora - ultima >= timedelta(days=REFERENCIAS_CADA_DIAS)


def medir(client, datos: dict, root: Path, publicadas: dict[str, str], secreto: str, referencias: str = "auto",
          ahora: datetime | None = None) -> str:
    """Mide y actualiza `datos`. Devuelve un resumen sin cifras del negocio (el registro es público)."""
    ahora = _ahora(ahora)
    datos["avisos"] = []
    medir_cuenta(client, datos, ahora)
    n = medir_propias(client, datos, publicadas, ahora)
    partes = [f"{n} publicaciones propias medidas"]
    try:
        cuentas = cargar_referencias(root, secreto)
        datos["lista_referencias"] = cuentas
    except Exception:
        cuentas = []
        datos["avisos"].append("No se pudo abrir config/referencias.enc (¿token nuevo?): hay que cifrar la lista "
                               "otra vez con referencias-cifrar. Las últimas cuentas conocidas están en lista_referencias.")
    if cuentas and (referencias == "si" or (referencias == "auto" and toca_referencias(datos, ahora))):
        bien, total = medir_referencias(client, datos, cuentas, ahora)
        partes.append(f"{bien} de {total} cuentas de referencia")
    datos["actualizado"] = _iso(ahora)
    return "; ".join(partes) + (f". Avisos: {len(datos['avisos'])}" if datos["avisos"] else ".")


# ── Pedir los datos desde fuera (revisión semanal) ────────
def _repo() -> str:
    url = subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True, text=True, check=True).stdout.strip()
    partes = [p for p in re.split(r"[/:]", url.removesuffix(".git")) if p]
    return "/".join(partes[-2:])


def descargar(destino: Path, referencias: str = "auto", repo: str | None = None, espera: int = 1200) -> dict:
    """Lanza «Medir Instagram» con una clave de un solo uso, espera y descifra la copia del registro."""
    repo = repo or _repo()
    privada, publica = nueva_clave()
    inicio = datetime.now(timezone.utc) - timedelta(seconds=30)
    lanzado = subprocess.run(["gh", "workflow", "run", FLUJO, "--repo", repo, "--ref", "main", "-f", f"para={publica}",
                              "-f", f"referencias={referencias}"], capture_output=True, text=True)
    if lanzado.returncode:
        raise RuntimeError(f"No se pudo lanzar «Medir Instagram»: {(lanzado.stderr or lanzado.stdout).strip()[:300]}")
    limite = time.monotonic() + espera
    candidatas: list[int] = []
    while time.monotonic() < limite:
        time.sleep(10)
        out = subprocess.run(["gh", "run", "list", "--repo", repo, "--workflow", FLUJO, "--event", "workflow_dispatch",
                              "--limit", "10", "--json", "databaseId,createdAt,status"],
                             capture_output=True, text=True, check=True).stdout
        runs = [r for r in json.loads(out) if (_fecha(r["createdAt"]) or inicio) >= inicio]
        candidatas = [r["databaseId"] for r in runs if r["status"] == "completed"]
        for run_id in sorted(candidatas, reverse=True):
            log = subprocess.run(["gh", "run", "view", str(run_id), "--repo", repo, "--log"],
                                 capture_output=True, text=True).stdout
            try:
                datos = abrir_copia(log, privada)
            except Exception:
                continue  # no es la nuestra o no trae copia
            destino.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
            return datos
        if runs and all(r["status"] == "completed" for r in runs) and candidatas:
            break
    raise RuntimeError("No ha llegado la copia cifrada. Mira la última ejecución de «Medir Instagram» (gh run list).")


# ── Informe ───────────────────────────────────────────────
def _med(xs: list) -> float | None:
    xs = [x for x in xs if isinstance(x, (int, float))]
    return statistics.median(xs) if xs else None


def _n(x: Any, dec: int = 0) -> str:
    if x is None:
        return "–"
    if isinstance(x, float) and dec:
        return f"{x:.{dec}f}".replace(".", ",")
    return f"{round(x):,}".replace(",", ".")


def clase(texto: str | None) -> str:
    """«captación» (se dirige a propietarios), «anuncio» (una casa en venta) u «otros» (consejos, zona, marca…)."""
    t = texto or ""
    if _CAPTACION.search(t):
        return "captación"
    if _ANUNCIO.search(t):
        return "anuncio"
    return "otros"


def _formato(m: dict) -> str:
    if m.get("producto") == "REELS" or m.get("tipo") == "VIDEO":
        return "reel"
    return {"CAROUSEL_ALBUM": "carrusel", "IMAGE": "imagen"}.get(m.get("tipo") or "", (m.get("tipo") or "?").lower())


def _semanas(media: list[dict], ahora: datetime, dias: int) -> float:
    recientes = [m for m in media if (_fecha(m.get("fecha")) or ahora) >= ahora - timedelta(days=dias)]
    return len(recientes) / (dias / 7)


def _linea(texto: str | None, n: int = 110) -> str:
    t = re.sub(r"\s+", " ", texto or "").strip()
    return t[:n] + ("…" if len(t) > n else "")


def resumen_referencias(datos: dict, ahora: datetime | None = None, dias: int = 60) -> dict:
    """Números por cuenta y lo que mejor funciona (relativo a lo normal de cada cuenta)."""
    ahora = _ahora(ahora)
    cuentas, piezas = [], []
    for u, ref in datos.get("referencias", {}).items():
        if not ref.get("historial"):
            continue
        hist = ref["historial"]
        seg = hist[-1].get("seguidores") or 0
        media = [m for m in ref.get("media", {}).values() if (_fecha(m.get("fecha")) or ahora) >= ahora - timedelta(days=dias)]
        inter = [((m.get("me_gusta") or 0) + (m.get("comentarios") or 0)) for m in media]
        base = _med(inter) or 1
        reels = [m for m in media if _formato(m) == "reel"]
        vistas_base = _med([m.get("vistas") for m in reels]) or None
        fila = {"usuario": u, "grupo": ref.get("grupo"), "nombre": ref.get("nombre"), "seguidores": seg,
                "crecimiento": seg - (hist[0].get("seguidores") or seg), "desde": hist[0]["fecha"],
                "por_semana": round(_semanas(media, ahora, 28), 1), "n": len(media),
                "reels_pct": round(100 * len(reels) / len(media)) if media else 0,
                "me_gusta": _med([m.get("me_gusta") for m in media]), "comentarios": _med([m.get("comentarios") for m in media]),
                "vistas_reel": vistas_base, "interaccion_pct": round(100 * base / seg, 2) if seg else None,
                "clases": {k: sum(1 for m in media if clase(m.get("texto")) == k) for k in ("captación", "anuncio", "otros")}}
        cuentas.append(fila)
        for m in media:
            i = (m.get("me_gusta") or 0) + (m.get("comentarios") or 0)
            piezas.append({"usuario": u, "grupo": ref.get("grupo"), "fecha": (m.get("fecha") or "")[:10],
                           "formato": _formato(m), "clase": clase(m.get("texto")), "interaccion": i,
                           "relativo": round(i / base, 2), "vistas": m.get("vistas"),
                           "vistas_relativo": round(m["vistas"] / vistas_base, 2) if m.get("vistas") and vistas_base else None,
                           "texto": _linea(m.get("texto")), "enlace": m.get("enlace")})
    cuentas.sort(key=lambda f: f["seguidores"] or 0, reverse=True)

    def por(clave: str) -> dict:
        grupos: dict[str, list] = {}
        for p in piezas:
            grupos.setdefault(p[clave], []).append(p["relativo"])
        return {k: {"n": len(v), "relativo": round(_med(v) or 0, 2)} for k, v in sorted(grupos.items())}

    return {"cuentas": cuentas, "por_formato": por("formato"), "por_clase": por("clase"),
            "mejores": sorted(piezas, key=lambda p: p["relativo"], reverse=True)[:20],
            "mejores_reels": sorted([p for p in piezas if p["vistas_relativo"]], key=lambda p: p["vistas_relativo"], reverse=True)[:10],
            "captacion": sorted([p for p in piezas if p["clase"] == "captación"], key=lambda p: p["relativo"], reverse=True)[:12]}


def resumen_propias(datos: dict, posts: dict[str, dict], ahora: datetime | None = None, dias: int = 28) -> dict:
    ahora = _ahora(ahora)
    filas = []
    for media_id, r in datos.get("propias", {}).items():
        cuando = _fecha(r.get("fecha"))
        if not cuando or cuando < ahora - timedelta(days=dias):
            continue
        p = posts.get(r.get("post_id") or "", {})
        met = r.get("metricas") or {}
        alcance = met.get("reach")
        inter = sum((r.get(k) or 0) for k in ("me_gusta", "comentarios")) + sum((met.get(k) or 0) for k in ("saved", "shares"))
        filas.append({"fecha": _iso(cuando)[:16], "post_id": r.get("post_id") or "(publicada a mano)",
                      "tema": p.get("tema"), "formato": _formato(r), "gancho": _linea((p.get("texto") or {}).get("gancho"), 70),
                      "horas": round((ahora - cuando).total_seconds() / 3600), "me_gusta": r.get("me_gusta"),
                      "comentarios": r.get("comentarios"), "alcance": alcance, "vistas": met.get("views"),
                      "guardados": met.get("saved"), "compartidos": met.get("shares"),
                      "visitas_perfil": met.get("profile_visits"), "seguidores_nuevos": met.get("follows"),
                      "interaccion_pct": round(100 * inter / alcance, 1) if alcance else None, "enlace": r.get("enlace")})
    filas.sort(key=lambda f: f["fecha"], reverse=True)

    def por(clave: str) -> dict:
        g: dict[str, list] = {}
        for f in filas:
            g.setdefault(f[clave] or "?", []).append(f)
        return {k: {"n": len(v), "alcance": _med([f["alcance"] for f in v]), "vistas": _med([f["vistas"] for f in v]),
                    "interaccion_pct": _med([f["interaccion_pct"] for f in v])} for k, v in sorted(g.items())}

    hist = datos.get("cuenta", {}).get("historial", [])
    cuenta = {}
    if hist:
        ult = hist[-1]
        hace = {d: next((h for h in reversed(hist) if h["fecha"] <= (ahora - timedelta(days=d)).date().isoformat()), None)
                for d in (7, 28)}
        cuenta = {"seguidores": ult.get("seguidores"),
                  **{f"cambio_{d}d": (ult.get("seguidores") or 0) - (h.get("seguidores") or 0) for d, h in hace.items() if h},
                  **{f"{k}_7d": sum((h.get(k) or 0) for h in hist[-7:]) for k in ("reach", "profile_views", "website_clicks")
                     if any(h.get(k) is not None for h in hist[-7:])}}
    return {"cuenta": cuenta, "publicaciones": filas, "por_formato": por("formato"), "por_tema": por("tema")}


def informe(datos: dict, posts: dict[str, dict], ahora: datetime | None = None, dias: int = 28) -> str:
    """Texto para la revisión semanal (privado: no se escribe nunca en el registro público)."""
    ahora = _ahora(ahora)
    pr, rf = resumen_propias(datos, posts, ahora, dias), resumen_referencias(datos, ahora)
    out = [f"MEDICIÓN DE INSTAGRAM · datos de {(_fecha(datos.get('actualizado')) or ahora).date()} · "
           f"referencias medidas el {(datos.get('referencias_medidas') or '–')[:10]}"]
    c = pr["cuenta"]
    if c:
        out.append(f"\nCUENTA: {_n(c.get('seguidores'))} seguidores · 7 días: {c.get('cambio_7d', '–'):+} · "
                   f"28 días: {c.get('cambio_28d', '–'):+}" if isinstance(c.get("cambio_7d"), int) else
                   f"\nCUENTA: {_n(c.get('seguidores'))} seguidores")
        extra = [f"{k.removesuffix('_7d')} {_n(v)}" for k, v in c.items() if k.endswith("_7d")]
        if extra:
            out.append("  Últimos 7 días: " + " · ".join(extra))
    out.append(f"\nNUESTRAS PUBLICACIONES (últimos {dias} días)")
    out.append("  fecha            pieza                              tema         formato   alcance vistas  ♥  💬 guard comp  inter%")
    for f in pr["publicaciones"]:
        out.append(f"  {f['fecha']:16} {f['post_id'][:34]:34} {str(f['tema'] or '')[:12]:12} {f['formato']:8} "
                   f"{_n(f['alcance']):>7} {_n(f['vistas']):>6} {_n(f['me_gusta']):>3} {_n(f['comentarios']):>3} "
                   f"{_n(f['guardados']):>5} {_n(f['compartidos']):>4} {_n(f['interaccion_pct'], 1):>6}  ({f['horas']} h)")
    for titulo, clave in (("  Por formato:", "por_formato"), ("  Por tema:", "por_tema")):
        if pr[clave]:
            out.append(titulo + " " + " · ".join(f"{k} n={v['n']} alcance~{_n(v['alcance'])} inter~{_n(v['interaccion_pct'], 1)}%"
                                                 for k, v in pr[clave].items()))
    if rf["cuentas"]:
        out.append("\nCUENTAS DE REFERENCIA (últimos 60 días)")
        out.append("  cuenta                       grupo  seguidores  Δ      /sem  reels%  ♥med  💬med  vistas_reel  inter%  capt/anun/otros")
        for f in rf["cuentas"]:
            cl = f["clases"]
            out.append(f"  {f['usuario'][:28]:28} {str(f['grupo'])[:6]:6} {_n(f['seguidores']):>10} {f['crecimiento']:+6} "
                       f"{_n(f['por_semana'], 1):>5} {f['reels_pct']:>6}  {_n(f['me_gusta']):>5} {_n(f['comentarios']):>5} "
                       f"{_n(f['vistas_reel']):>11} {_n(f['interaccion_pct'], 2):>6}  {cl['captación']}/{cl['anuncio']}/{cl['otros']}")
        out.append("  Rendimiento relativo (1 = lo normal de cada cuenta) por formato: " +
                   " · ".join(f"{k} {_n(v['relativo'], 2)} (n={v['n']})" for k, v in rf["por_formato"].items()))
        out.append("  … y por tipo: " + " · ".join(f"{k} {_n(v['relativo'], 2)} (n={v['n']})" for k, v in rf["por_clase"].items()))
        for titulo, clave, campo in (("LO QUE MÁS FUNCIONA (interacción frente a lo normal de su cuenta)", "mejores", "relativo"),
                                     ("REELS CON MÁS VISUALIZACIONES (frente a lo normal de su cuenta)", "mejores_reels", "vistas_relativo"),
                                     ("CAPTACIÓN: PUBLICACIONES PARA PROPIETARIOS", "captacion", "relativo")):
            if rf[clave]:
                out.append(f"\n{titulo}")
                for p in rf[clave]:
                    out.append(f"  ×{_n(p[campo], 2):>5} {p['usuario'][:24]:24} {p['fecha']} {p['formato']:8} {p['clase']:9} "
                               f"«{p['texto']}» {p['enlace'] or ''}")
    errores = [(u, r["error"]) for u, r in datos.get("referencias", {}).items() if r.get("error")]
    if errores or datos.get("avisos"):
        out.append("\nAVISOS")
        out += [f"  · {a}" for a in datos.get("avisos", [])]
        out += [f"  · @{u}: {_linea(e, 160)}" for u, e in errores]
    return "\n".join(out)
