"""Vídeos reales de stock (Pexels) para los reels: catálogo, descarga y muestrario.

El catálogo vive en content/clips.yaml. Los archivos se descargan en build/clips/ (en GitHub Actions,
con caché); si un clip no está, la diapositiva se genera con el fondo de marca de siempre.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from .config import Settings, load_yaml

USER_AGENT = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/124.0 Safari/537.36")


@dataclass(frozen=True)
class Clip:
    id: str
    pexels: int | None = None
    archivo: str | None = None
    pagina: str | None = None
    autor: str | None = None
    descripcion: str = ""
    inicio: float = 0.0
    encuadre: float = 0.5
    temas: tuple[str, ...] = field(default_factory=tuple)

    @property
    def filename(self) -> str:
        return f"{self.id}-{self.pexels or 'local'}.mp4"

    def fingerprint(self) -> str:
        """Lo que cambia el resultado del vídeo (para la caché de piezas)."""
        return f"{self.id}|{self.pexels}|{self.archivo}|{self.inicio}|{self.encuadre}"


def clips_file(settings: Settings) -> Path:
    return settings.root / "content" / "clips.yaml"


def clips_dir(settings: Settings) -> Path:
    custom = settings.get_env("ISLAPARAISO_CLIPS_DIR")
    return Path(custom) if custom else settings.root / "build" / "clips"


def load_clips(settings: Settings) -> dict[str, Clip]:
    path = clips_file(settings)
    if not path.exists():
        return {}
    raw = (load_yaml(path) or {}).get("clips") or {}
    out: dict[str, Clip] = {}
    for cid, c in raw.items():
        c = c or {}
        out[str(cid)] = Clip(
            id=str(cid),
            pexels=int(c["pexels"]) if c.get("pexels") else None,
            archivo=c.get("archivo"),
            pagina=c.get("pagina"),
            autor=c.get("autor"),
            descripcion=str(c.get("descripcion") or ""),
            inicio=float(c.get("inicio") or 0),
            encuadre=float(c["encuadre"]) if c.get("encuadre") is not None else 0.5,
            temas=tuple(c.get("temas") or ()),
        )
    return out


def validate_clips(catalog: dict[str, Clip]) -> list[str]:
    errors = []
    for cid, c in catalog.items():
        if not (c.archivo or c.pexels):
            errors.append(f"clips.yaml: «{cid}» necesita «archivo» o «pexels»")
        if not 0 <= c.encuadre <= 1:
            errors.append(f"clips.yaml: «{cid}» tiene un encuadre fuera de 0-1")
        if c.inicio < 0:
            errors.append(f"clips.yaml: «{cid}» tiene un inicio negativo")
    return errors


def clip_path(settings: Settings, clip: Clip) -> Path:
    return clips_dir(settings) / clip.filename


def available(settings: Settings, clip: Clip) -> Path | None:
    p = clip_path(settings, clip)
    return p if p.exists() and p.stat().st_size > 10_000 else None


def used_clip_ids(posts) -> list[str]:
    seen: list[str] = []
    for post in posts:
        for s in post.slides:
            cid = s.data.get("clip")
            if cid and cid not in seen:
                seen.append(str(cid))
    return seen


# ── Descarga ───────────────────────────────────────────────────
def _get(url: str, headers: dict | None = None, timeout: int = 120) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _api_file_url(clip: Clip, api_key: str) -> str | None:
    """Con la API de Pexels (opcional) elige la versión vertical más ligera que llegue a 1920 px de alto."""
    data = json.loads(_get(f"https://api.pexels.com/videos/videos/{clip.pexels}", {"Authorization": api_key}, 30))
    files = [f for f in data.get("video_files") or [] if f.get("link") and f.get("file_type") == "video/mp4"]
    if not files:
        return None
    portrait_ok = [f for f in files if (f.get("height") or 0) >= 1920 and (f.get("height") or 0) >= (f.get("width") or 0)]
    if portrait_ok:
        return min(portrait_ok, key=lambda f: f["height"])["link"]
    return max(files, key=lambda f: (f.get("height") or 0) * (f.get("width") or 0))["link"]


# Los vídeos de Pexels con id por debajo de ~31 millones siguen un patrón de nombre conocido: si «archivo» no
# está puesto (o falla), se busca la versión que exista, primero las verticales.
_TAMANOS = ("hd_1080_1920", "uhd_1440_2560", "uhd_2160_3840", "uhd_1440_2732", "uhd_2560_1440", "hd_1920_1080",
            "uhd_3840_2160", "hd_720_1280", "hd_1280_720")
_FPS = (25, 30, 24, 60, 50)


def _existe(url: str) -> bool:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT}, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status == 200
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def buscar_archivo(pexels: int) -> str | None:
    """URL directa de un vídeo de Pexels a partir de su id (solo ids con el patrón antiguo)."""
    if pexels > 31_300_000:
        return None
    for t in _TAMANOS:
        for f in _FPS:
            url = f"https://videos.pexels.com/video-files/{pexels}/{pexels}-{t}_{f}fps.mp4"
            if _existe(url):
                return url
    return None


def _is_video(path: Path) -> bool:
    """¿Es un vídeo de verdad? (una página de error en HTML no lo es, aunque ffprobe la «lea»)."""
    if not shutil.which("ffprobe"):
        return path.stat().st_size > 200_000
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                        "-show_entries", "stream=codec_name:format=format_name,duration", "-of", "json", str(path)],
                       capture_output=True, text=True)
    try:
        info = json.loads(r.stdout or "{}")
        fmt = info.get("format") or {}
        streams = info.get("streams") or []
        return (bool(streams) and streams[0].get("codec_name") in {"h264", "hevc", "vp9", "av1", "mpeg4"}
                and any(k in fmt.get("format_name", "") for k in ("mp4", "mov", "matroska", "webm"))
                and float(fmt.get("duration") or 0) > 0.5)
    except (ValueError, TypeError):
        return False


def aligerar(origen: Path, destino: Path, clip: Clip, max_mb: float = 25, segundos: float = 16) -> None:
    """Guarda el clip. Los muy pesados (4K largos) se reducen a lo que usa un reel: alto 1920 y unos segundos."""
    if origen.stat().st_size > max_mb * 1e6 and shutil.which("ffmpeg"):
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-t", f"{clip.inicio + segundos:.2f}", "-i", str(origen),
               "-vf", "scale=1080:1920:force_original_aspect_ratio=increase:force_divisible_by=2", "-r", "30", "-an",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-f", "mp4", str(destino)]
        if subprocess.run(cmd, capture_output=True).returncode == 0 and _is_video(destino):
            origen.unlink(missing_ok=True)
            return
    origen.replace(destino)


def download_clip(settings: Settings, clip: Clip) -> tuple[bool, str]:
    """Descarga un clip si no está ya. Devuelve (ok, mensaje). Nunca lanza excepciones."""
    target = clip_path(settings, clip)
    if available(settings, clip):
        return True, "ya estaba"
    target.parent.mkdir(parents=True, exist_ok=True)
    candidates: list[tuple[str, str]] = []
    api_key = settings.get_env("PEXELS_API_KEY")
    if clip.archivo:
        candidates.append(("archivo", clip.archivo))
    if clip.pexels:
        if api_key:
            candidates.append(("api", ""))
        candidates.append(("patrón", ""))
        candidates.append(("pexels", f"https://www.pexels.com/download/video/{clip.pexels}/"))
    errors = []
    for how, url in candidates:
        try:
            if how == "api":
                url = _api_file_url(clip, api_key) or ""
                if not url:
                    raise ValueError("la API no devuelve archivos")
            elif how == "patrón":
                url = buscar_archivo(clip.pexels) or ""
                if not url:
                    raise ValueError("no hay archivo con el nombre habitual")
            data = _get(url)
            tmp = target.with_suffix(".part")
            tmp.write_bytes(data)
            if not _is_video(tmp):
                tmp.unlink(missing_ok=True)
                raise ValueError("no es un vídeo válido")
            aligerar(tmp, target, clip)
            return True, f"descargado ({how}, {len(data) / 1e6:.1f} MB) {url if how == 'patrón' else ''}".strip()
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError, OSError) as e:
            errors.append(f"{how}: {getattr(e, 'code', '') or ''} {e}".strip())
    return False, "; ".join(errors) or "sin origen"


def download_clips(settings: Settings, ids: list[str] | None = None) -> dict:
    catalog = load_clips(settings)
    ids = ids or list(catalog)
    ok, failed = [], []
    for cid in ids:
        clip = catalog.get(cid)
        if not clip:
            failed.append((cid, "no está en clips.yaml"))
            continue
        good, msg = download_clip(settings, clip)
        (ok if good else failed).append((cid, msg))
    return {"ok": ok, "failed": failed}


# ── Muestrario (para elegir clips de un vistazo) ───────────────
def contact_sheet(settings: Settings, out: Path, ids: list[str] | None = None, cols: int = 6) -> Path | None:
    """Hoja con un fotograma de cada clip descargado, ya con el color de marca y recortado a 9:16."""
    from PIL import Image, ImageDraw, ImageFont

    from .video import GRADE, frame_filter

    catalog = load_clips(settings)
    ids = ids or list(catalog)
    tiles = []
    tmp_dir = clips_dir(settings) / "_muestrario"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    for cid in ids:
        clip = catalog.get(cid)
        path = available(settings, clip) if clip else None
        if not path:
            continue
        for k, t in enumerate((clip.inicio + 0.5, clip.inicio + 2.5)):
            jpg = tmp_dir / f"{cid}-{k}.jpg"
            vf = frame_filter(clip.encuadre, 360, 640) + "," + GRADE
            r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(path),
                                "-frames:v", "1", "-vf", vf, str(jpg)], capture_output=True)
            if r.returncode == 0 and jpg.exists():
                tiles.append((cid, k, jpg))
    if not tiles:
        return None
    w, h, label = 360, 640, 44
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * (h + label)), (247, 247, 243))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 20)
    except OSError:
        font = ImageFont.load_default()
    for i, (cid, k, jpg) in enumerate(tiles):
        x, y = (i % cols) * w, (i // cols) * (h + label)
        with Image.open(jpg) as im:
            sheet.paste(im.convert("RGB"), (x, y))
        draw.text((x + 10, y + h + 10), f"{cid} · {k + 1}", fill=(49, 55, 62), font=font)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, "JPEG", quality=85)
    return out


def fotos(settings: Settings, out: Path, ids: list[str] | None = None, lado: int = 2200) -> list[Path]:
    """Un fotograma entero de cada clip descargado (para elegir fotos de la web)."""
    out.mkdir(parents=True, exist_ok=True)
    hechas = []
    for cid, clip in load_clips(settings).items():
        if (ids and cid not in ids) or not available(settings, clip):
            continue
        destino = out / f"{cid}.jpg"
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{clip.inicio + 0.8:.2f}",
               "-i", str(clips_dir(settings) / clip.filename), "-frames:v", "1",
               "-vf", f"scale='min({lado},iw)':'min({lado},ih)':force_original_aspect_ratio=decrease", "-q:v", "3", str(destino)]
        if subprocess.run(cmd, capture_output=True).returncode == 0:
            hechas.append(destino)
    return hechas
