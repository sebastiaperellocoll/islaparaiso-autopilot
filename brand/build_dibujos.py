"""Dibujos de línea de las piezas (templates/dibujos/*.svg), con el mismo trazo que el logotipo.

Todos comparten el lienzo 900×420 y se apoyan en la base (y=420), que en las piezas coincide con la
línea de suelo. Colores por variables CSS, para que sirvan sobre fondo claro, oscuro o de color:
  --linea  color del trazo          --copa  el único relleno (como la copa del árbol del logotipo)
  --bg     color del fondo (para que una forma tape a la que tiene detrás)

Uso:  python brand/build_dibujos.py        (y, para verlos: python -m islaparaiso dibujos)
"""
from __future__ import annotations

import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "templates" / "dibujos"
SUELO = 420


def l(*d: str, w: float | None = None, dash: str = "") -> str:
    extra = (f' stroke-width="{w}"' if w else "") + (f' stroke-dasharray="{dash}"' if dash else "")
    return f'<path class="l" d="{" ".join(d)}"{extra}/>'


def tapa(*d: str) -> str:
    """Forma con relleno de fondo: oculta lo que tiene detrás."""
    return f'<path class="l t" d="{" ".join(d)}"/>'


def copa(cx, cy, rx, ry, giro: float = 0, borde: bool = False) -> str:
    t = f' transform="rotate({giro} {cx} {cy})"' if giro else ""
    return f'<ellipse class="c{" l" if borde else ""}" cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}"{t}/>'


def elipse(cx, cy, rx, ry, giro: float = 0, cubre: bool = False) -> str:
    t = f' transform="rotate({giro} {cx} {cy})"' if giro else ""
    return f'<ellipse class="l{" t" if cubre else ""}" cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}"{t}/>'


def rotulo(x, y, txt, size=34, ancla="middle", espacio=2) -> str:
    return (f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{ancla}" letter-spacing="{espacio}" '
            f'class="r">{txt}</text>')


def tejas(x0, x1, y, n) -> str:
    w = (x1 - x0) / n
    return f"M{x0} {y}" + "".join(f" a{w / 2:.1f} {w / 2:.1f} 0 0 0 {w:.1f} 0" for _ in range(n))


def arbol(cx, cy=250, rx=42, ry=56, base=SUELO) -> str:
    return copa(cx, cy, rx, ry) + l(f"M{cx} {cy + 12} V{base}")


def cipres(cx, cy=300, rx=24, ry=88, base=SUELO) -> str:
    return elipse(cx, cy, rx, ry) + l(f"M{cx} {cy + ry * .35:.0f} V{base}")


def persiana(x0, y0, x1, y1, lamas=7) -> str:
    """Hoja de persiana mallorquina: marco y lamas."""
    m = 9
    paso = (y1 - y0 - 2 * m) / (lamas + 1)
    d = f"M{x0} {y0} H{x1} V{y1} H{x0} Z "
    d += " ".join(f"M{x0 + m} {y0 + m + paso * (i + 1):.1f} H{x1 - m}" for i in range(lamas))
    return l(d)


def ventanita(x, y, w=22, h=30) -> str:
    return f"M{x} {y} h{w} v{h} h{-w} z"


def portal(cx, r, arranque, base=SUELO) -> str:
    return f"M{cx - r} {base} V{arranque} a{r} {r} 0 0 1 {2 * r} 0 V{base}"


def dovelas(cx, cy, r0, r1, angulos) -> str:
    return " ".join(f"M{cx + r0 * math.cos(math.radians(a)):.1f} {cy - r0 * math.sin(math.radians(a)):.1f} "
                    f"L{cx + r1 * math.cos(math.radians(a)):.1f} {cy - r1 * math.sin(math.radians(a)):.1f}" for a in angulos)


def marge(x0, x1, alto=46, base=SUELO, semilla=0) -> str:
    """Pared seca («marge»): dos hiladas de piedra con las juntas a distinta distancia."""
    y0, ym = base - alto, base - alto / 2
    pasos = [44, 58, 38, 66, 50, 42, 60, 36]
    d = f"M{x0} {base} V{y0} H{x1} V{base} M{x0} {ym} H{x1}"
    for fila, (ya, yb) in enumerate(((y0, ym), (ym, base))):
        x, i = x0 + (28 if fila else 0), semilla + fila * 3
        while True:
            x += pasos[i % len(pasos)]
            i += 1
            if x >= x1 - 14:
                break
            d += f" M{x} {ya} V{yb}"
    return l(d)


# ── Los dibujos ───────────────────────────────────────────────────────────────
def casa() -> str:
    s = cipres(122, 322, 24, 76)
    s += l("M196 66 H584", tejas(206, 574, 66, 10), "M220 88 V420 M560 88 V420")
    s += l(portal(390, 52, 312), portal(390, 76, 312), dovelas(390, 312, 52, 76, [25, 58, 90, 122, 155]), "M390 260 V420")
    for x in (262, 466):
        s += l(f"M{x} 190 V112 H{x + 52} V190 M{x - 8} 190 H{x + 60} M{x + 26} 112 V190")
        s += persiana(x - 30, 110, x - 4, 190, 5) + persiana(x + 56, 110, x + 82, 190, 5)
    s += l("M560 206 H762", tejas(566, 750, 206, 5), "M742 226 V420", "M608 420 V310 H694 V420 M651 310 V420",
           ventanita(634, 252, 34, 34))
    return s + arbol(838, 244, 44, 60)


def finca() -> str:
    s = l("M118 420 V262 L262 168 L406 262 V420")
    s += l("M338 218 V70 H478 V420", ventanita(390, 112, 36, 48), ventanita(424, 236, 30, 42))
    s += l(portal(262, 34, 344), ventanita(156, 290, 32, 42), ventanita(249, 238, 26, 34))
    s += copa(632, 262, 70, 52) + elipse(706, 250, 62, 48) + l("M668 374 C664 340 682 322 668 286 M668 330 C684 314 692 306 702 290")
    s += cipres(556, 268, 20, 92, 374) + marge(478, 862, 46) + elipse(800, 106, 34, 34)
    return s


def molino() -> str:
    cx, cy, R = 470, 152, 146
    s = l("M392 420 L414 176 H526 L548 420", "M410 176 L470 112 L530 176")
    s += l("M236 420 V344 H399 M541 344 H704 V420", portal(470, 25, 372), ventanita(459, 236, 22, 30), ventanita(459, 298, 22, 30),
           portal(310, 22, 384), ventanita(606, 372, 30, 26))
    puntas = []
    for i in range(6):
        a = math.radians(90 + 60 * i + 14)
        ux, uy, nx, ny = math.cos(a), -math.sin(a), math.sin(a), math.cos(a)
        puntas.append((cx + R * ux, cy + R * uy))
        d = f"M{cx} {cy} L{cx + R * ux:.1f} {cy + R * uy:.1f}"
        a0, a1, an = 46, R - 4, 25
        d += (f" M{cx + a0 * ux:.1f} {cy + a0 * uy:.1f} l{an * nx:.1f} {an * ny:.1f} "
              f"L{cx + a1 * ux + an * nx:.1f} {cy + a1 * uy + an * ny:.1f} l{-an * nx:.1f} {-an * ny:.1f}")
        for k in (1, 2, 3):
            r = a0 + (a1 - a0) * k / 4
            d += f" M{cx + r * ux:.1f} {cy + r * uy:.1f} l{an * nx:.1f} {an * ny:.1f}"
        s += l(d)
    s += l("M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in puntas) + " Z", w=2.5)
    s += elipse(cx, cy, 10, 10, cubre=True)
    s += copa(792, 378, 27, 42) + copa(828, 322, 22, 36, 24) + copa(762, 318, 21, 34, -22) + copa(800, 284, 17, 28, 6)
    return s + l("M792 360 V420") + cipres(150, 340, 20, 62)


def pueblo() -> str:
    s = l("M20 420 V318 L86 274 L152 318 V420", "M152 344 H238 V420")
    s += l("M252 420 V134 H326 V420 M244 134 H334 M252 134 L289 74 L326 134 M289 74 V48 M279 58 H299",
           "M275 204 V176 a14 14 0 0 1 28 0 V204 Z", ventanita(279, 262, 20, 30))
    s += l("M326 236 L420 188 L514 236 V420", portal(420, 30, 356)) + elipse(420, 268, 23, 23) + l("M420 245 V291 M397 268 H443")
    s += l("M514 304 H606 V420", "M606 334 L670 290 L734 334 V420", "M734 360 H808 V420")
    s += l(*[ventanita(x, y) for x, y in ((56, 338), (94, 338), (174, 370), (536, 330), (566, 330), (642, 350), (678, 350), (760, 384))])
    return s + copa(852, 326, 26, 56) + l("M852 342 V420")


def llave() -> str:
    s = l("M300 306 H716 a18 18 0 0 1 0 36 H300", "M328 290 V358 M348 290 V358", "M596 342 V402 H628 V376 H656 V412 H690 V342")
    s += elipse(206, 324, 96, 96, cubre=True) + elipse(206, 324, 56, 56)
    s += f'<g transform="rotate(-10 120 150)">' + tapa("M52 208 V112 L120 62 L188 112 V208 Z") + elipse(120, 96, 7, 7) \
        + copa(148, 148, 17, 23) + l("M148 156 V208 M76 208 V164 H108 V208") + "</g>"
    return s + elipse(150, 232, 30, 30)


def cala() -> str:
    s = l("M324 312 H900") + l("M676 312 a62 62 0 0 1 124 0")
    s += l("M0 208 H150 C188 208 192 246 226 258 C268 272 258 314 298 326 C330 336 326 390 372 420",
           "M40 268 C84 258 110 298 156 292", "M96 346 C150 334 176 378 232 376")
    s += copa(124, 74, 92, 36) + elipse(66, 100, 54, 22, cubre=True) + elipse(186, 94, 52, 22, cubre=True)
    s += l("M120 208 C112 172 130 146 122 104 M121 152 C104 140 92 134 78 121 M123 142 C142 130 160 124 178 115")
    s += tapa("M488 344 Q584 404 684 344 Z") + l("M582 344 V196 M582 204 L664 330 H582 M582 226 L520 330 H582")
    s += l("M400 388 q18 -12 36 0 t36 0", "M700 388 q18 -12 36 0 t36 0 t36 0", "M560 404 q18 -10 36 0 t36 0", "M806 348 q14 -9 28 0 t28 0")
    return s


def almendro() -> str:
    s = l("M432 420 C448 372 430 336 448 296 C430 250 380 240 338 196", "M478 420 C480 372 474 334 480 300 C504 250 562 246 606 190",
          "M463 300 C460 244 472 196 466 112", "M398 240 C372 232 340 250 304 244", "M540 242 C570 250 596 256 634 246",
          "M466 196 C492 176 514 152 522 112", "M463 216 C440 190 420 170 408 126")
    flores = [(338, 190, 17), (304, 242, 15), (360, 214, 13), (408, 120, 18), (424, 160, 13), (466, 104, 17), (524, 106, 18), (500, 160, 13),
              (610, 186, 18), (640, 246, 15), (576, 218, 14), (372, 168, 12), (556, 146, 13), (270, 206, 12), (666, 206, 12), (440, 78, 11), (496, 72, 12)]
    for i, (x, y, r) in enumerate(flores):
        if i % 4 == 0:
            for k in range(5):
                a = math.radians(72 * k - 90)
                s += f'<ellipse class="l t" cx="{x + r * .8 * math.cos(a):.1f}" cy="{y + r * .8 * math.sin(a):.1f}" rx="{r * .62:.1f}" ry="{r * .62:.1f}"/>'
            s += copa(x, y, round(r * .42, 1), round(r * .42, 1))
        else:
            s += copa(x, y, r, round(r * 1.15, 1))
    for x, y in ((356, 408), (398, 412), (540, 410), (588, 406), (628, 413)):
        s += copa(x, y, 9, 5)
    return s + marge(690, 880, 46, semilla=2) + marge(20, 250, 46)


def papeles() -> str:
    s = l("M520 118 H598 V420")
    s += tapa("M262 420 V56 H436 L512 132 V420") + l("M436 56 V132 H512", "M304 186 H466 M304 226 H466 M304 266 H420")
    s += l("M304 362 q12 -40 24 0 t24 -6 q10 -26 18 0 t40 -6") + copa(448, 342, 32, 38)
    s += f'<g transform="rotate(27 700 250)">' + tapa("M680 396 V96 a20 20 0 0 1 40 0 V396 L700 446 Z") + l("M680 148 H720 M680 372 H720 M720 110 h14 v92") + "</g>"
    return s + arbol(150, 270, 40, 54)


def puerta() -> str:
    s = l("M306 420 V398 H594 V420", portal(450, 120, 214, 398), portal(450, 90, 214, 398), dovelas(450, 214, 90, 120, [0, 30, 60, 90, 120, 150, 180]))
    s += l("M360 214 H540 M450 124 V398", "M382 244 H430 V306 H382 Z M470 244 H518 V306 H470 Z M382 326 H430 V384 H382 Z M470 326 H518 V384 H470 Z")
    s += l("M450 214 L396 142 M450 214 L504 142") + elipse(440, 316, 5, 5) + elipse(460, 316, 5, 5)
    s += l("M190 420 L178 346 H274 L262 420", "M170 346 H282") + copa(226, 274, 46, 62) + l("M226 292 V346")
    s += l("M646 420 L634 346 H730 L718 420", "M626 346 H738", "M682 346 C668 296 646 284 634 238", "M682 346 C676 286 686 250 694 206", "M682 346 C702 300 722 290 742 250")
    return s


def ventana() -> str:
    s = l("M352 292 V66 H548 V292 M450 66 V292 M352 170 H548", "M332 292 H568 V312 H332 Z")
    s += persiana(236, 60, 340, 296, 11) + persiana(560, 60, 664, 296, 11)
    for x in (392, 506):
        s += tapa(f"M{x - 20} 292 L{x - 26} 258 H{x + 26} L{x + 20} 292 Z") + copa(x, 232, 27, 27) + l(f"M{x} 240 V258")
    s += l("M286 420 V384 M614 420 V384 M270 384 H630")
    s += f'<g transform="translate(126 81) scale(.79)">' + tapa("M528 384 C516 342 540 326 548 320 L543 298 L557 307 H570 L584 298 L580 322 C596 338 600 364 592 384 Z") + l("M592 380 C620 382 622 350 610 342") + "</g>"
    return s + arbol(786, 262, 42, 58) + cipres(112, 326, 22, 74)


def mercado() -> str:
    s = l("M206 148 L244 62 H656 L694 148", tejas(206, 694, 148, 8))
    s += l(*[f"M{244 + (656 - 244) * i / 8:.1f} 62 L{206 + (694 - 206) * i / 8:.1f} 148" for i in range(1, 8)])
    s += l("M240 178 V420 M660 178 V420 M204 304 H696 M204 304 V326 H696 V304")
    for k, x in enumerate((262, 396, 530)):
        for i in range(4):
            s += (copa if k != 1 else elipse)(x + 18 + i * 24, 258, 14, 14)
        s += tapa(f"M{x} 304 V264 H{x + 108} V304") + l(f"M{x} 284 H{x + 108}")
    for x in (296, 336, 566, 606):
        s += l(f"M{x} 172 V190") + elipse(x, 212, 9, 22)
    return s + l("M300 420 V372 H380 V420 M300 396 H380", "M520 420 V372 H600 V420 M520 396 H600") + arbol(802, 262, 42, 58) + cipres(104, 330, 22, 70)


def plano() -> str:
    s = l("M300 396 H170 V28 H706 V396 H362", w=9)
    s += l("M450 28 V168 M450 226 V396 M170 212 H286 M344 212 H450 M450 244 H566 M624 244 H706", w=7)
    s += l("M362 396 V336 a60 60 0 0 0 -60 60", "M450 168 H392 a58 58 0 0 0 58 58", "M344 212 V270 a58 58 0 0 1 -58 -58", "M566 244 V302 a58 58 0 0 0 58 -58", w=3)
    s += l("M226 40 H332 M520 40 H640 M182 270 V346 M694 80 V180 M694 290 V360", w=3)
    s += l("M560 72 H676 V200 H560 Z M574 86 H612 V112 H574 Z M624 86 H662 V112 H624 Z M560 132 H676", w=4)
    s += copa(246, 312, 38, 38) + l("M200 74 H300 V132 H200 Z M200 90 H300 M382 60 H430 V150 H382 Z", w=4)
    s += l("M490 372 H600 V330 H490 Z M490 346 H600", w=4)
    return s + l("M752 28 V396 M738 28 H766 M738 396 H766", w=3) + rotulo(790, 224, "m²", 34, "start")


def cartel() -> str:
    s = l("M118 420 V232 L270 128 L422 232 V420", "M346 180 V112 H382 V204", portal(270, 34, 344), ventanita(166, 268, 40, 54), ventanita(334, 268, 40, 54))
    s += arbol(508, 280, 44, 60)
    s += l("M620 420 V56 M602 84 H834 M654 84 V110 M812 84 V110") + tapa("M640 110 H826 V246 H640 Z")
    return s + rotulo(733, 168, "SE", 40) + rotulo(733, 218, "VENDE", 40) + marge(660, 880, 40, semilla=1)


def mapa() -> str:
    d = (HERE / "mallorca.txt").read_text(encoding="utf-8").strip()
    s = f'<g transform="translate(176 12)">{l(d)}</g>'
    s += l("M424 92 V154") + copa(424, 70, 32, 42) + l("M424 78 V154") + elipse(424, 156, 10, 4)
    s += l("M60 120 q16 -11 32 0 t32 0", "M92 356 q16 -11 32 0 t32 0", "M716 96 q16 -11 32 0 t32 0 t32 0", "M742 330 q16 -11 32 0 t32 0", "M706 392 q14 -9 28 0 t28 0")
    return s


def maleta() -> str:
    s = l("M70 236 C210 40 500 6 690 86", dash="2 18")
    s += tapa("M700 92 L760 70 L734 124 L726 106 Z")
    s += l("M336 420 V214 a24 24 0 0 1 24 -24 H584 a24 24 0 0 1 24 24 V420", "M422 190 V150 a18 18 0 0 1 18 -18 H504 a18 18 0 0 1 18 18 V190",
           "M392 190 V420 M552 190 V420", "M376 420 V402 M568 420 V402")
    s += l("M522 164 C560 168 574 196 580 222") + copa(584, 254, 22, 32) + elipse(583, 232, 4, 4)
    s += l("M756 420 C768 346 750 300 766 236", "M766 236 C730 196 694 200 668 226", "M766 236 C752 184 718 160 684 166", "M766 236 C776 184 808 160 842 168",
           "M766 236 C802 198 840 204 862 232", "M766 236 C768 200 774 176 788 150")
    return s + copa(752, 246, 9, 9) + copa(780, 248, 9, 9) + cipres(160, 344, 20, 60)


def energia() -> str:
    s = ""
    for i, letra in enumerate("ABCDEFG"):
        y, fin = 14 + i * 56, 250 + i * 46
        d = f"M120 {y} H{fin} l24 21 -24 21 H120 Z"
        s += f'<path class="{"c l" if i == 1 else "l"}" d="{d}"/>' + rotulo(150, y + 32, letra, 30, "middle", 0)
    s += l("M622 420 V272 L722 204 L822 272 V420", portal(722, 24, 366), ventanita(654, 300, 28, 38), ventanita(762, 300, 28, 38))
    return s + elipse(760, 86, 30, 30) + l(*[f"M{760 + 42 * math.cos(math.radians(a)):.0f} {86 + 42 * math.sin(math.radians(a)):.0f} "
                                             f"L{760 + 58 * math.cos(math.radians(a)):.0f} {86 + 58 * math.sin(math.radians(a)):.0f}" for a in range(0, 360, 45)])


def monedas() -> str:
    s = ""
    for x, n in ((170, 3), (316, 5), (462, 8)):
        for i in range(n):
            y = 402 - i * 32
            s += tapa(f"M{x - 60} {y - 24} V{y} a60 18 0 0 0 120 0 V{y - 24}")
        top = 402 - (n - 1) * 32 - 24
        s += elipse(x, top, 60, 18, cubre=True) + (copa(x, top, 36, 9) if n == 8 else "")
    s += l("M612 420 V150 a18 18 0 0 1 18 -18 H786 a18 18 0 0 1 18 18 V420", "M640 164 H776 V220 H640 Z")
    for f in range(3):
        for c in range(3):
            x, y = 640 + c * 50, 248 + f * 52
            s += f'<path class="{"c l" if (f, c) == (2, 2) else "l"}" d="M{x} {y} h36 v34 h-36 z"/>'
    return s


def lupa() -> str:
    s = l("M40 420 V322 L104 278 L168 322 V420", "M168 346 H246 V420", ventanita(74, 346), ventanita(112, 346), ventanita(192, 370))
    s += l("M700 420 V330 H790 V420", ventanita(722, 356), ventanita(752, 356))
    s += tapa("M566 300 L596 270 L690 364 a21 21 0 0 1 -30 30 Z") + elipse(452, 184, 168, 168, cubre=True) + elipse(452, 184, 146, 146)
    s += l("M356 262 V166 L452 100 L548 166 V262 M336 262 H568", portal(444, 24, 220, 262), ventanita(376, 186, 28, 34)) + copa(514, 206, 18, 25) + l("M514 212 V262")
    return s + arbol(846, 282, 34, 48)


def calendario() -> str:
    s = l("M284 420 V92 H616 V420 M284 168 H616", "M356 64 V118 M450 64 V118 M544 64 V118")
    for f in range(4):
        for c in range(5):
            x, y = 324 + c * 63, 208 + f * 54
            s += copa(x, y, 23, 23) if (f, c) == (1, 3) else l(f"M{x - 11} {y} H{x + 11}")
    s += l("M503 262 l8 10 l16 -20")
    return s + arbol(752, 262, 46, 62) + l("M130 420 V300 L190 260 L250 300 V420", portal(190, 18, 376)) + cipres(70, 350, 18, 56)


def foguero() -> str:
    s = l("M30 420 V300 L94 258 L158 300 V420", ventanita(64, 326), ventanita(102, 326), "M746 420 V284 H846 V420 M736 284 H856", ventanita(768, 316), ventanita(806, 316))
    s += l("M452 372 C356 336 366 250 424 196 C422 238 452 250 456 218 C464 166 436 122 470 58 C496 124 562 176 550 250 C564 242 570 226 570 210 C610 284 574 352 500 372")
    s += '<path class="c" d="M470 370 C426 340 436 296 468 258 C472 296 524 310 498 370 Z"/>'
    s += l("M318 420 L590 356 M330 356 L600 420 M372 420 L470 372 L560 420")
    for x, y in ((392, 148), (560, 132), (606, 176), (350, 198), (520, 60), (420, 92)):
        s += copa(x, y, 6, 8)
    return s + l("M214 420 V336 M214 336 C196 320 196 300 214 284 C232 300 232 320 214 336", "M676 420 V336 M676 336 C658 320 658 300 676 284 C694 300 694 320 676 336")


def navidad() -> str:
    s = l("M60 420 V226 L168 152 L276 226 V420", portal(168, 34, 344), ventanita(94, 262, 34, 46), ventanita(208, 262, 34, 46))
    s += l("M624 420 V176 H830 V420 M606 176 H848", tejas(616, 838, 176, 6), portal(727, 36, 344), ventanita(656, 236, 34, 46), ventanita(764, 236, 34, 46))
    for (x0, y0, x1, y1, h) in ((276, 226, 624, 176, 92),):
        s += l(f"M{x0} {y0} Q{(x0 + x1) / 2} {(y0 + y1) / 2 + h * 1.6} {x1} {y1}")
        for i in range(1, 10):
            t = i / 10
            xm, ym = (x0 + x1) / 2, (y0 + y1) / 2 + h * 1.6
            x = (1 - t) ** 2 * x0 + 2 * t * (1 - t) * xm + t * t * x1
            y = (1 - t) ** 2 * y0 + 2 * t * (1 - t) * ym + t * t * y1
            s += l(f"M{x:.0f} {y:.0f} v8") + copa(round(x), round(y) + 19, 8, 11)
    s += l(*[f"M450 84 L{450 + r * math.cos(math.radians(a)):.1f} {84 + r * math.sin(math.radians(a)):.1f}" for a, r in
             [(-90, 62), (90, 62), (0, 62), (180, 62), (45, 34), (135, 34), (225, 34), (315, 34)]])
    return s + elipse(450, 350, 22, 46) + l("M450 366 V420")


def olivo() -> str:
    s = copa(466, 132, 124, 78) + elipse(340, 196, 100, 64, cubre=True) + elipse(594, 186, 104, 66, cubre=True)
    s += l("M404 420 C440 388 398 350 432 310 C448 290 424 262 396 246", "M532 420 C498 388 544 352 508 312 C494 290 514 262 552 240",
           "M470 420 C458 384 484 350 468 316 C462 290 470 262 468 220", "M446 366 C440 350 448 340 452 330")
    for x, y, g in ((300, 180, 30), (344, 214, -20), (384, 176, 60), (560, 170, -40), (612, 206, 20), (640, 168, 70), (430, 110, 20), (486, 92, -30), (520, 140, 50)):
        s += f'<path class="l" d="M{x - 11} {y} q11 -12 22 0 q-11 12 -22 0" transform="rotate({g} {x} {y})"/>'
    return s + marge(40, 350, 46, semilla=1) + marge(590, 870, 46, semilla=4)


def cajas() -> str:
    s = l("M280 420 V286 H474 V420 M377 286 V330 M354 330 H400", "M474 332 H626 V420 M550 332 V364", "M318 286 V164 H442 V286 M318 164 L286 132 M442 164 L474 132")
    s += l("M352 252 V220 L380 200 L408 220 V252 Z", "M506 400 H540 M506 386 H528")
    s += l("M722 420 V210 M690 420 H754") + tapa("M672 210 L692 138 H752 L772 210 Z")
    s += l("M152 420 L142 352 H226 L216 420 M134 352 H234") + copa(184, 278, 48, 64) + l("M184 296 V352")
    return s + l("M346 164 C340 130 364 118 372 92 M372 164 C372 138 398 130 396 104") + copa(372, 82, 10, 14, 20) + copa(400, 94, 10, 14, 30)


def camara() -> str:
    s = l("M250 300 V318 M250 318 L178 420 M250 318 L322 420 M250 318 V420") + tapa("M194 96 H306 a16 16 0 0 1 16 16 V284 a16 16 0 0 1 -16 16 H194 a16 16 0 0 1 -16 -16 V112 a16 16 0 0 1 16 -16 Z")
    s += l("M204 252 V190 L250 158 L296 190 V252 Z") + copa(250, 124, 9, 9) + l("M240 282 H260")
    s += l("M356 150 L420 118 M362 200 H430 M356 250 L420 282", w=3)
    s += l("M520 420 V340 a20 20 0 0 1 40 0 V366 H720 V340 a20 20 0 0 1 40 0 V420", "M560 340 V292 a20 20 0 0 1 20 -20 H700 a20 20 0 0 1 20 20 V340", "M520 398 H760")
    s += l("M566 60 H714 V196 H566 Z M640 60 V196 M566 128 H714")
    return s + l("M826 420 L818 362 H882 L874 420") + copa(850, 298, 34, 50) + l("M850 312 V362")


def herramientas() -> str:
    s = l("M150 420 L134 300 H290 L274 420 M126 300 H298", "M134 300 a78 70 0 0 1 156 0") + copa(212, 300, 60, 13)
    s += l("M560 420 L606 70 M716 420 L670 70 M592 70 H684", *[f"M{606 - (y - 70) * 46 / 350 + 2:.0f} {y} H{670 + (y - 70) * 46 / 350 - 2:.0f}" for y in (130, 195, 260, 325, 385)])
    s += f'<g transform="rotate(-32 420 270)">' + tapa("M352 150 H488 a10 10 0 0 1 10 10 V190 a10 10 0 0 1 -10 10 H352 a10 10 0 0 1 -10 -10 V160 a10 10 0 0 1 10 -10 Z") \
        + l("M498 174 H520 V236 H420 V268") + tapa("M408 268 H432 V392 a12 12 0 0 1 -24 0 Z") + "</g>"
    return s + arbol(826, 268, 42, 58)


def balcon() -> str:
    """Terraza con vistas: barandilla, mesa, dos tazas y el mar al fondo."""
    s = l("M0 196 H900", "M606 196 a66 66 0 0 1 132 0") + l("M120 232 q16 -11 32 0 t32 0", "M470 224 q16 -11 32 0 t32 0 t32 0", "M760 236 q16 -11 32 0 t32 0")
    s += l("M20 420 V278 M880 420 V278 M20 278 H880 M20 296 H880", *[f"M{x} 296 V420" for x in range(62, 880, 42)])
    s += tapa("M330 420 V330 H300 V312 H560 V330 H530 V420 Z") + l("M330 420 V330 M530 420 V330")
    s += tapa("M366 312 V280 H402 V312 Z") + l("M402 288 a10 10 0 0 1 0 20", "M376 268 c-6 -10 6 -16 0 -26 M392 268 c-6 -10 6 -16 0 -26") + tapa("M452 312 L446 262 H498 L492 312 Z") + copa(472, 226, 32, 42)
    return s + l("M472 238 V262")


def estaciones() -> str:
    """El mismo árbol, cuatro veces: pelado, en flor, con sombra y con fruta."""
    s = ""
    for i, x in enumerate((126, 342, 558, 774)):
        s += l(f"M{x} 420 V250 M{x} 320 L{x - 40} 266 M{x} 300 L{x + 42} 246 M{x - 24} 288 L{x - 26} 250")
        if i == 1:
            for dx, dy in ((-40, -18), (0, -52), (42, -38), (-22, -50), (24, -70), (60, -8), (-58, 4)):
                s += copa(x + dx, 264 + dy, 12, 14)
        elif i == 2:
            s += copa(x, 226, 78, 84) + l(f"M{x} 420 V250 M{x} 320 L{x - 40} 266 M{x} 300 L{x + 42} 246")
        elif i == 3:
            s += elipse(x, 226, 78, 84)
            for dx, dy in ((-34, -20), (18, -44), (40, 12), (-8, 24), (-46, 30), (10, -8)):
                s += copa(x + dx, 226 + dy, 10, 10)
    return s


DIBUJOS = {f.__name__: f for f in (casa, finca, molino, pueblo, llave, cala, almendro, papeles, puerta, ventana, mercado, plano, cartel,
                                   mapa, maleta, energia, monedas, lupa, calendario, foguero, navidad, olivo, cajas, camara, herramientas,
                                   balcon, estaciones)}


def build() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for nombre, f in DIBUJOS.items():
        (OUT / f"{nombre}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" class="dibujo" viewBox="0 0 900 420" aria-hidden="true">{f()}</svg>\n', encoding="utf-8")
    print(f"{len(DIBUJOS)} dibujos en {OUT}: " + ", ".join(DIBUJOS))


if __name__ == "__main__":
    build()
