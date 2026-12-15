"""Miniatura del video: "ESTRATEGIA NASDAQ" -> "ESTRATEGIA DE ORO".
Entrada: originales/miniatura_yt.jpg  Salida: originales/miniatura_oro.jpg
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = Path(__file__).parent
F = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
S = 4

im = Image.open(BASE / "originales/miniatura_yt.jpg").convert("RGB")
W, H = im.size
a = np.asarray(im).astype(np.float32)
L = a.mean(2)

# 1) borrar "NASDAQ" (letras + sombra) y rellenar con el papel de alrededor
X0, Y0, X1, Y1 = 76, 144, 812, 298
R = np.zeros((H, W), np.uint8)
R[Y0:Y1, X0:X1] = 1
anillo = cv2.dilate(R, np.ones((61, 61), np.uint8)) - R
sat = a.max(2) - a.min(2)
papel = (anillo > 0) & (L > 205) & (sat < 18)               # solo papel (ni pastilla azul ni letras)
papel[Y1 - 2:, :] = False                                   # ni el borde del grafico
keep = papel.astype(np.float32)
# color del papel: mediana del papel de alrededor + leve degradé suave (sigma grande)
med = np.median(a[papel], axis=0)
num = cv2.GaussianBlur(a * keep[..., None], (0, 0), 30)
den = cv2.GaussianBlur(keep, (0, 0), 30)[..., None]
peso = np.clip(den / 0.15, 0, 1)                      # lejos del papel -> mediana
bg = (num / np.maximum(den, 1e-3)) * peso + med * (1 - peso)
# textura: grano copiado de una zona limpia de papel
ref = a[20:120, 0:90]
std = float(ref.std(axis=(0, 1)).mean())
rng = np.random.default_rng(2)
grano = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 0.8)
grano = grano / grano.std() * 1.6
bg += grano[..., None]
m = cv2.GaussianBlur(R.astype(np.float32), (0, 0), 3)
m = np.maximum(m, R * 1.0)
out = a * (1 - m[..., None]) + bg * m[..., None]
im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

# 2) escribir "DE ORO" con el mismo peso, tamano y sombra que tenia "NASDAQ"
capa = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
d = ImageDraw.Draw(capa)
cap = 138                                                   # alto de mayusculas del original
f = ImageFont.truetype(F, 100 * S)
bb = f.getbbox("H")
f = ImageFont.truetype(F, round(100 * S * cap * S / (bb[3] - bb[1])))
txt = "DE ORO"
track = -0.04 * f.size
ws = [f.getlength(txt[: i + 1]) - f.getlength(txt[:i]) for i in range(len(txt))]
total = sum(ws) + track * (len(txt) - 1)
cx, top = 447 * S, 152 * S
x = cx - total / 2
y = top - f.getbbox("H")[1]
sombra = Image.new("RGBA", capa.size, (0, 0, 0, 0))
ds = ImageDraw.Draw(sombra)
xx = x
for ch, w in zip(txt, ws):
    ds.text((xx + 2 * S, y + 5 * S), ch, font=f, fill=(0, 0, 0, 95))
    xx += w + track
capa.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(4 * S)))
xx = x
for ch, w in zip(txt, ws):
    d.text((xx, y), ch, font=f, fill=(14, 14, 14, 255))
    xx += w + track
capa = capa.resize((W, H), Image.LANCZOS)
im = Image.alpha_composite(im.convert("RGBA"), capa).convert("RGB")
im.save(BASE / "originales/miniatura_oro.jpg", quality=95)
print("OK originales/miniatura_oro.jpg")
