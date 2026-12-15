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

# 2) pastilla naranja detrás de "Claude", conservando las letras originales
gx0, gy0, gx1, gy1 = 485, 411, 809, 484          # caja de las letras de "Claude"
px0, py0, px1, py1 = gx0 - 30, gy0 - 14, gx1 + 30, gy1 + 23
reg = np.array(im.crop((px0, py0, px1, py1))).astype(float)
lum = reg.mean(axis=2)
alpha = np.clip((lum.max() - lum) / (lum.max() - 20), 0, 1)[..., None]
pill = Image.new("L", ((px1 - px0) * S, (py1 - py0) * S), 0)
ImageDraw.Draw(pill).rounded_rectangle((0, 0, pill.width - 1, pill.height - 1), radius=30 * S, fill=255)
pill = np.array(pill.resize((px1 - px0, py1 - py0), Image.LANCZOS)).astype(float)[..., None] / 255
fondo = reg * (1 - pill) + np.array(NARANJA) * pill
out = fondo * (1 - alpha) + np.array(NEGRO) * alpha
im.paste(Image.fromarray(out.astype(np.uint8)), (px0, py0))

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

im.save(BASE / "originales/01_editada.png")
print("OK originales/01_editada.png")
