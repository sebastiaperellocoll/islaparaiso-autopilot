"""Redibuja en vectorial el logotipo de Isla Paraíso Properties (casa, torre, árbol y bancales).

Es el mismo logotipo que usáis en islaparaisoproperties.com y en Canva: la geometría se ha medido
sobre aquel diseño y el texto se convierte en trazos a partir de Montserrat Bold.

Uso:  python brand/build_logo.py
Salida:
  brand/logo.svg              logotipo horizontal para fondos claros
  brand/logo-claro.svg        logotipo horizontal para fondos oscuros
  brand/logo-compacto*.svg    el mismo, con el texto más grande: cabecera de las piezas de Instagram
  brand/simbolo.svg           símbolo solo, en cuadrado redondeado (favicon e iconos)
  brand/avatar.svg            foto de perfil 1080×1080
  brand/avatar-instagram.png  (si hay Playwright y un navegador)

No hace falta volver a ejecutarlo salvo que cambie el logotipo.
Requiere: fonttools y brotli (pip install fonttools brotli).
"""
from __future__ import annotations

import math
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

HERE = Path(__file__).resolve().parent
FONT = HERE / "fonts" / "montserrat-latin-wght-normal.woff2"

PIZARRA = "#31373E"   # gris pizarra del logotipo
SALVIA = "#B4BDBC"    # verde salvia de la copa del árbol
NIEBLA = "#E3E8E8"    # fondo claro del logotipo
CAL = "#F7F7F3"       # blanco cal

# ── Símbolo (unidades medidas sobre el original) ──────────────────────────────
CX, CY, R = 563.0, 822.0, 459.6          # cuenco: semicírculo inferior
STROKE = 20.0
BANCALES = [(136.6, 1893.6, 1139.5), (194.1, 1742.1, 828.2), (244.5, 1634.9, 561.5)]


def _cortes(c0, r0, c1, r1):
    """Puntos de corte entre dos circunferencias."""
    (x0, y0), (x1, y1) = c0, c1
    d = math.hypot(x1 - x0, y1 - y0)
    a = (r0 * r0 - r1 * r1 + d * d) / (2 * d)
    h = math.sqrt(max(r0 * r0 - a * a, 0))
    xm, ym = x0 + a * (x1 - x0) / d, y0 + a * (y1 - y0) / d
    return [(xm + h * (y1 - y0) / d, ym - h * (x1 - x0) / d), (xm - h * (y1 - y0) / d, ym + h * (x1 - x0) / d)]


def simbolo(trazo: str, copa: str, tronco: str | None = None, grosor: float = STROKE) -> str:
    """El símbolo como grupo SVG: caja aproximada 93..1034 × 99..1292."""
    izq, der = CX - R, CX + R
    partes = [f'<ellipse cx="901" cy="533" rx="122" ry="153" fill="{copa}"/>']
    lineas = [
        "M527 {y:.1f} V109 H901 V313".format(y=_en_bancal(0, 527)),                    # torre
        "M454 672 H{x:.1f} V492 L405 292 L709 492 V{y:.1f}".format(x=izq, y=_en_bancal(0, 709)),  # casa
        "M782 842 H{x:.1f}".format(x=CX + math.sqrt(R * R - 20 * 20)),                # suelo del árbol
        f"M{izq:.1f} {_en_bancal(0, izq):.1f} V{CY} A{R} {R} 0 0 0 {CX + math.sqrt(R * R - 20 * 20):.1f} 842",  # cuenco
    ]
    for i, (x, y, r) in enumerate(BANCALES):
        pts = sorted(_cortes((x, y), r, (CX, CY), R))
        fin = pts[-1]
        ini = (izq, y - math.sqrt(r * r - (izq - x) ** 2)) if i == 0 else pts[0]
        lineas.append(f"M{ini[0]:.1f} {ini[1]:.1f} A{r} {r} 0 0 1 {fin[0]:.1f} {fin[1]:.1f}")
    partes.append(f'<path d="{" ".join(lineas)}" fill="none" stroke="{trazo}" stroke-width="{grosor}" '
                  'stroke-linecap="round" stroke-linejoin="round"/>')
    partes.append(f'<path d="M901 563 V782" fill="none" stroke="{tronco or trazo}" stroke-width="{grosor}" '
                  'stroke-linecap="round"/>')
    return "".join(partes)


def _en_bancal(i: int, x: float) -> float:
    cx, cy, r = BANCALES[i]
    return cy - math.sqrt(r * r - (x - cx) ** 2)


SYM_BOX = (92.0, 98.0, 942.0, 1195.0)   # x, y, ancho, alto (con el grosor del trazo)


# ── Texto ────────────────────────────────────────────────────────────────────
def _instancia(peso: int = 700) -> TTFont:
    return instantiateVariableFont(TTFont(str(FONT)), {"wght": peso}, inplace=False)


def texto(font: TTFont, palabra: str, cuerpo: float, ancho: float) -> tuple[str, float]:
    """Palabra en trazos, con el espaciado justo para ocupar `ancho`. Devuelve (path, ancho real)."""
    gs, cmap, upm, hmtx = font.getGlyphSet(), font.getBestCmap(), font["head"].unitsPerEm, font["hmtx"]
    k = cuerpo / upm
    nombres = [cmap[ord(c)] for c in palabra]

    def caja(n):
        bp = BoundsPen(gs)
        gs[n].draw(bp)
        return bp.bounds or (0, 0, 0, 0)

    natural = sum(hmtx[n][0] for n in nombres) - caja(nombres[0])[0] - (hmtx[nombres[-1]][0] - caja(nombres[-1])[2])
    track = (ancho / k - natural) / (len(nombres) - 1)
    x, partes = -caja(nombres[0])[0], []
    for n in nombres:
        pen = SVGPathPen(gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        gs[n].draw(TransformPen(pen, (k, 0, 0, -k, x * k, 0)))
        if pen.getCommands():
            partes.append(pen.getCommands())
        x += hmtx[n][0] + track
    return " ".join(partes), ancho


def horizontal(font: TTFont, trazo: str, copa: str) -> str:
    """Símbolo a la izquierda y, a la derecha, ISLA PARAISO sobre PROPERTIES (proporciones del original)."""
    k = 121 / SYM_BOX[3]                       # el símbolo mide 121 de alto y 95 de ancho
    d1, w1 = texto(font, "ISLA PARAISO", 24.1, 214.5)
    d2, w2 = texto(font, "PROPERTIES", 10.7, 97.5)
    x0 = 128.0
    sym = f'<g transform="scale({k:.5f}) translate({-SYM_BOX[0]} {-SYM_BOX[1]})">{simbolo(trazo, copa)}</g>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {x0 + w1 + 1:.1f} 121" role="img" '
            f'aria-label="Isla Paraíso Properties">{sym}'
            f'<path fill="{trazo}" transform="translate({x0} 62)" d="{d1}"/>'
            f'<path fill="{trazo}" transform="translate({x0 + (w1 - w2) / 2:.2f} 91)" d="{d2}"/></svg>\n')


def compacto(font: TTFont, trazo: str, copa: str) -> str:
    """Igual que el horizontal, con el texto más grande respecto al símbolo: para leerse en el móvil."""
    k = 121 / SYM_BOX[3]
    d1, w1 = texto(font, "ISLA PARAISO", 46, 409)
    d2, w2 = texto(font, "PROPERTIES", 20.5, 187)
    x0 = 122.0
    sym = (f'<g transform="scale({k:.5f}) translate({-SYM_BOX[0] + 4} {-SYM_BOX[1]})">'
           f'{simbolo(trazo, copa, grosor=26)}</g>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {x0 + w1 + 1:.1f} 121" role="img" '
            f'aria-label="Isla Paraíso Properties">{sym}'
            f'<path fill="{trazo}" transform="translate({x0} 66)" d="{d1}"/>'
            f'<path fill="{trazo}" transform="translate({x0 + (w1 - w2) / 2:.2f} 106)" d="{d2}"/></svg>\n')


def colocado(lado: float, cx: float, cy: float, trazo: str, copa: str, grosor: float = STROKE) -> str:
    k = lado / SYM_BOX[3]
    return (f'<g transform="translate({cx - (SYM_BOX[0] + SYM_BOX[2] / 2) * k:.2f} '
            f'{cy - (SYM_BOX[1] + SYM_BOX[3] / 2) * k:.2f}) scale({k:.5f})">{simbolo(trazo, copa, grosor=grosor)}</g>')


def build() -> None:
    font = _instancia()
    (HERE / "logo.svg").write_text(horizontal(font, PIZARRA, SALVIA), encoding="utf-8")
    (HERE / "logo-claro.svg").write_text(horizontal(font, CAL, "#8E9A99"), encoding="utf-8")
    (HERE / "logo-compacto.svg").write_text(compacto(font, PIZARRA, SALVIA), encoding="utf-8")
    (HERE / "logo-compacto-claro.svg").write_text(compacto(font, CAL, "#8E9A99"), encoding="utf-8")
    (HERE / "simbolo.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" role="img" aria-label="Isla Paraíso Properties">'
        f'<rect width="100" height="100" rx="22" fill="{PIZARRA}"/>{colocado(72, 50, 50, CAL, "#8E9A99", 34)}</svg>\n',
        encoding="utf-8")
    W = 1080
    (HERE / "avatar.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {W}" width="{W}" height="{W}">'
        f'<rect width="{W}" height="{W}" fill="{NIEBLA}"/>{colocado(640, W / 2, W / 2, PIZARRA, SALVIA, 26)}</svg>\n',
        encoding="utf-8")
    hechos = ["logo.svg", "logo-claro.svg", "logo-compacto.svg", "logo-compacto-claro.svg", "simbolo.svg", "avatar.svg"]
    if _png(HERE / "avatar.svg", HERE / "avatar-instagram.png", W):
        hechos.append("avatar-instagram.png")
    print("Logotipo generado:", ", ".join(hechos))


def _png(svg: Path, png: Path, size: int) -> bool:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return False
    import sys

    sys.path.insert(0, str(HERE.parent / "src"))
    from islaparaiso.navegador import abrir

    html = svg.with_suffix(".tmp.html")
    html.write_text(f'<!doctype html><body style="margin:0">{svg.read_text(encoding="utf-8")}', encoding="utf-8")
    try:
        with sync_playwright() as pw:
            browser = abrir(pw)
            page = browser.new_page(viewport={"width": size, "height": size})
            page.goto(html.resolve().as_uri())
            page.screenshot(path=str(png))
            browser.close()
    finally:
        html.unlink(missing_ok=True)
    return True


if __name__ == "__main__":
    build()
