"""Retoque de la portada: "Claude" con pastilla naranja (como la amarilla de
Mercado Libre) y una flecha que sale de "Libre" y apunta a "Claude".
Genera originales/01_editada.png a partir de originales/01.webp."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BASE = Path(__file__).parent
SUBIR = 24                       # cuánto suben las líneas 1 y 2 para hacer lugar
NARANJA = (240, 118, 42)
NEGRO = (17, 17, 20)
S = 4
import sys
ESTILO = sys.argv[1] if len(sys.argv) > 1 else "plano"   # plano | blanco | negro | oscuro | brillo
DESTINO = sys.argv[2] if len(sys.argv) > 2 else "originales/01_editada.png"

im = Image.open(BASE / "originales/01.webp").convert("RGB")
W, H = im.size
bg = (248, 245, 253)

orig = np.array(im).astype(float)

def rellenar(a, y0, y1, x0=0, x1=None):
    """Rellena filas y0..y1 con un degradé vertical entre la fila de arriba y la de abajo."""
    x1 = x1 or a.shape[1]
    top, bot = a[y0 - 1, x0:x1], a[y1, x0:x1]
    for y in range(y0, y1):
        t = (y - y0 + 1) / (y1 - y0 + 1)
        a[y, x0:x1] = top * (1 - t) + bot * t

# 1) subir líneas 1-2 (título + pastilla amarilla)
a = orig.copy()
a[180 - SUBIR:405 - SUBIR] = orig[180:405]
rellenar(a, 405 - SUBIR, 405)

# 1b) correr "con" a la izquierda para dejar aire antes de la pastilla
CORRER = 22
cx0, cx1, cy0, cy1 = 285, 466, 405, 492
a[cy0:cy1, cx0 - CORRER:cx1 - CORRER] = orig[cy0:cy1, cx0:cx1]
fila = a[cy0 - 1, cx1 - CORRER:cx1]
for y in range(cy0, cy1):   # el hueco que deja "con" se completa con el fondo
    t = (y - cy0) / (cy1 - cy0)
    a[y, cx1 - CORRER:cx1] = a[cy0 - 1, cx1 - CORRER:cx1] * (1 - t) + a[cy1, cx1 - CORRER:cx1] * t
im = Image.fromarray(a.clip(0, 255).astype(np.uint8))

# 2) pastilla de "Claude", conservando la forma de las letras originales
gx0, gy0, gx1, gy1 = 485, 411, 809, 484          # caja de las letras de "Claude"
px0, py0, px1, py1 = gx0 - 30, gy0 - 14, gx1 + 30, gy1 + 23
G = 50                                           # margen para el brillo
rx0, ry0, rx1, ry1 = px0 - G, py0 - G, px1 + G, py1 + G
reg = np.array(im.crop((rx0, ry0, rx1, ry1))).astype(float)
rw, rh = rx1 - rx0, ry1 - ry0

def mascara(dibujo):
    m = Image.new("L", (rw * S, rh * S), 0)
    dibujo(ImageDraw.Draw(m))
    return m.resize((rw, rh), Image.LANCZOS)

def arr(m):
    return np.array(m).astype(float)[..., None] / 255

caja = (G * S, G * S, (G + px1 - px0) * S - 1, (G + py1 - py0) * S - 1)
pill_m = mascara(lambda d: d.rounded_rectangle(caja, radius=30 * S, fill=255))
pill = arr(pill_m)
# letras: sólo dentro de la pastilla, a partir de la oscuridad del original
lum = reg.mean(axis=2)
txt = np.clip((246 - lum) / (246 - 20), 0, 1)[..., None] * pill
txt_m = Image.fromarray((txt[..., 0] * 255).astype(np.uint8))

def mezclar(base, color, a):
    return base * (1 - a) + np.array(color, dtype=float) * a

def degrade(c_arriba, c_abajo):
    t = np.linspace(0, 1, rh)[:, None, None]
    t = np.clip((t * rh - G) / (py1 - py0), 0, 1)
    return np.array(c_arriba, float) * (1 - t) + np.array(c_abajo, float) * t

def brillo(m, radio, fuerza):
    return arr(m.filter(ImageFilter.GaussianBlur(radio))) * fuerza

out = reg.copy()
if ESTILO == "plano":
    out = mezclar(out, NARANJA, pill)
    out = mezclar(out, NEGRO, txt)
else:
    out = mezclar(out, (255, 120, 40), brillo(pill_m, 22, 0.55))      # halo neón exterior
    out = mezclar(out, (255, 150, 70), brillo(pill_m, 8, 0.35))
    if ESTILO == "oscuro":
        out = mezclar(out, (255, 122, 40), pill)                       # borde naranja
        borde = mascara(lambda d: d.rounded_rectangle(
            (caja[0] + 5 * S, caja[1] + 5 * S, caja[2] - 5 * S, caja[3] - 5 * S), radius=26 * S, fill=255))
        out = out * (1 - arr(borde)) + degrade((40, 26, 22), (22, 16, 14)) * arr(borde)
        out = mezclar(out, (255, 120, 40), brillo(txt_m, 10, 0.9))      # letras con luz
        out = mezclar(out, (255, 236, 220), txt)
    else:
        out = out * (1 - pill) + degrade((255, 150, 72), (226, 86, 22)) * pill
        brillo_sup = mascara(lambda d: d.rounded_rectangle(
            (caja[0] + 4 * S, caja[1] + 3 * S, caja[2] - 4 * S, caja[1] + (py1 - py0) * S * 0.45),
            radius=26 * S, fill=255))
        out = mezclar(out, (255, 255, 255), arr(brillo_sup) * (0.22 if ESTILO == "brillo" else 0.10))
        filo = mascara(lambda d: d.rounded_rectangle(caja, radius=30 * S, outline=255, width=2 * S))
        out = mezclar(out, (255, 214, 170), arr(filo) * 0.7)            # filo de luz en el borde
        if ESTILO == "negro":
            out = mezclar(out, NEGRO, txt)
        else:
            sombra = txt_m.filter(ImageFilter.GaussianBlur(5))
            out = mezclar(out, (120, 40, 0), arr(sombra) * 0.55 * pill)  # sombra suave de las letras
            out = mezclar(out, (255, 255, 255), txt)
im.paste(Image.fromarray(out.clip(0, 255).astype(np.uint8)), (rx0, ry0))

# 3) flecha curva desde la derecha de "Libre" hasta "Claude"
capa = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
d = ImageDraw.Draw(capa)
p0 = (908, 330 - SUBIR + 6)       # sale del costado derecho de la pastilla amarilla
p3 = (px1 + 16, (py0 + py1) / 2)  # llega al costado derecho de la naranja
c1, c2 = (985, p0[1] + 10), (975, p3[1] - 5)
pts = []
for i in range(61):
    t = i / 60
    x = (1-t)**3*p0[0] + 3*(1-t)**2*t*c1[0] + 3*(1-t)*t**2*c2[0] + t**3*p3[0]
    y = (1-t)**3*p0[1] + 3*(1-t)**2*t*c1[1] + 3*(1-t)*t**2*c2[1] + t**3*p3[1]
    pts.append((x * S, y * S))
d.line(pts, fill=NEGRO, width=7 * S, joint="curve")
# punta
import math
(ax, ay), (bx, by) = pts[-4], pts[-1]
ang = math.atan2(by - ay, bx - ax)
L = 24 * S
for s in (+0.55, -0.55):
    d.line([(bx, by), (bx - L * math.cos(ang + s), by - L * math.sin(ang + s))], fill=NEGRO, width=7 * S)
for x, y in (pts[0], pts[-1]):
    r = 3.5 * S
    d.ellipse((x - r, y - r, x + r, y + r), fill=NEGRO)
capa = capa.resize((W, H), Image.LANCZOS)
im.paste(capa, (0, 0), capa)

im.save(BASE / DESTINO)
print("OK", DESTINO, ESTILO)
