"""Enlaces con parámetros UTM, para saber qué visitas trae Instagram."""
from __future__ import annotations

from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


def with_params(url: str, params: dict[str, str | None]) -> str:
    """Añade parámetros a una URL sin duplicar ni borrar los que ya tenga."""
    parts = urlsplit(url)
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    for key, value in params.items():
        if value:
            query[key] = value
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


def enlace(brand: dict, destino: str, *, contenido: str | None = None) -> str:
    """Enlace a la web de la inmobiliaria (clave de `enlaces` en brand.yaml), con UTM."""
    base = (brand.get("enlaces") or {}).get(destino) or brand.get("marca", {}).get("web")
    if not base:
        raise ValueError(f"No hay URL para «{destino}» en config/brand.yaml → enlaces")
    utm = brand.get("utm", {})
    return with_params(base, {
        "utm_source": utm.get("source", "instagram"),
        "utm_medium": utm.get("medium", "social"),
        "utm_campaign": f"{utm.get('campaign_prefix', 'islaparaiso')}_{destino}",
        "utm_content": contenido,
    })


def bio_link(base_url: str) -> str:
    """URL para la biografía de Instagram: la página de enlaces."""
    return base_url.rstrip("/") + "/enlaces/"
