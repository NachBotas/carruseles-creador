"""Unifica slides de un carrusel: mismo tamaño (1080x1350), mismo encabezado
(foto + usuario + tilde) y mismo pie (puntitos + flecha) en todas.

Uso:  python3 unificar.py [slides.json]
Cada slide define "contenido": [x0, y0, x1, y1], la zona de la imagen original
que se conserva tal cual (sin el encabezado ni los puntitos viejos).
"""
import json, math, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1350
S = 2  # supersampling para bordes suaves
BG_TOP, BG_BOT = (247, 244, 254), (236, 234, 253)
TEXTO = (17, 17, 20)
AZUL = (36, 128, 240)
AMARILLO = (252, 209, 12)
GRIS_PUNTO = (207, 206, 213)
GRIS_FLECHA = (92, 91, 109)
FUENTE = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"

# Geometría fija (en px finales)
AVATAR = 88
HEADER_CY = 92
ZONA = (150, 1250)          # alto disponible para el contenido
PUNTOS_CY = 1296
PUNTO_R, PUNTO_GAP = 9, 38
FLECHA_X1 = 1010


def fondo():
    g = Image.new("RGB", (W, H))
    px = g.load()
    for y in range(H):
        t = y / (H - 1)
        c = tuple(round(a + (b - a) * t) for a, b in zip(BG_TOP, BG_BOT))
        for x in range(W):
            px[x, y] = c
    return g


def avatar(ruta):
    im = Image.open(ruta).convert("RGB")
    lado = min(im.size)
    im = im.crop(((im.width - lado) // 2, (im.height - lado) // 2,
                  (im.width + lado) // 2, (im.height + lado) // 2))
    big = AVATAR * S
    im = im.resize((big, big), Image.LANCZOS)
    m = Image.new("L", (big, big), 0)
    # recorte un poco hacia adentro para eliminar el borde blanco de la foto
    ImageDraw.Draw(m).ellipse((2 * S, 2 * S, big - 2 * S, big - 2 * S), fill=255)
    out = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    out.paste(im, (0, 0), m)
    ImageDraw.Draw(out).ellipse((2 * S, 2 * S, big - 2 * S, big - 2 * S),
                                outline=AMARILLO + (255,), width=4 * S)
    return out.resize((AVATAR, AVATAR), Image.LANCZOS)


def tilde(tam):
    big = tam * S * 2
    im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c, n = big / 2, 12
    pts = []
    for i in range(n * 2):
        r = big * (0.5 if i % 2 == 0 else 0.42)
        a = math.pi * i / n - math.pi / 2
        pts.append((c + r * math.cos(a), c + r * math.sin(a)))
    d.polygon(pts, fill=AZUL)
    d.ellipse((big * 0.08, big * 0.08, big * 0.92, big * 0.92), fill=AZUL)
    d.line([(big * 0.29, big * 0.52), (big * 0.44, big * 0.66), (big * 0.71, big * 0.37)],
           fill="white", width=int(big * 0.11), joint="curve")
    return im.resize((tam, tam), Image.LANCZOS)


def encabezado(canvas, usuario, perfil):
    f = ImageFont.truetype(FUENTE, 38)
    tw = f.getlength(usuario)
    t = 36
    total = AVATAR + 22 + tw + 12 + t
    x = round((W - total) / 2)
    canvas.paste(avatar(perfil), (x, HEADER_CY - AVATAR // 2), avatar(perfil))
    d = ImageDraw.Draw(canvas)
    tx = x + AVATAR + 22
    d.text((tx, HEADER_CY), usuario, font=f, fill=TEXTO, anchor="lm")
    tl = tilde(t)
    canvas.paste(tl, (round(tx + tw + 12), HEADER_CY - t // 2), tl)


def pie(canvas, actual, total):
    capa = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    ancho = (total - 1) * PUNTO_GAP
    x0 = W / 2 - ancho / 2
    for i in range(total):
        cx, r = x0 + i * PUNTO_GAP, PUNTO_R
        col = AMARILLO if i == actual else GRIS_PUNTO
        d.ellipse(((cx - r) * S, (PUNTOS_CY - r) * S, (cx + r) * S, (PUNTOS_CY + r) * S), fill=col)
    if actual < total - 1:  # sin flecha en la última slide
        y, lw = PUNTOS_CY * S, 4 * S
        d.line([((FLECHA_X1 - 58) * S, y), (FLECHA_X1 * S, y)], fill=GRIS_FLECHA, width=lw)
        d.line([((FLECHA_X1 - 20) * S, y - 18 * S), (FLECHA_X1 * S, y), ((FLECHA_X1 - 20) * S, y + 18 * S)],
               fill=GRIS_FLECHA, width=lw, joint="curve")
    capa = capa.resize((W, H), Image.LANCZOS)
    canvas.paste(capa, (0, 0), capa)


def contenido(canvas, ruta, caja):
    im = Image.open(ruta).convert("RGB").crop(tuple(caja))
    alto = ZONA[1] - ZONA[0]
    k = min(W / im.width, alto / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    # máscara con bordes difuminados para que no se note la unión con el fondo
    m = Image.new("L", im.size, 0)
    pad = 24
    ImageDraw.Draw(m).rectangle((pad, pad, im.width - pad, im.height - pad), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(pad / 2))
    x = (W - im.width) // 2
    y = ZONA[0] + (alto - im.height) // 2
    canvas.paste(im, (x, y), m)


def main():
    cfg_path = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).with_name("slides.json"))
    base = cfg_path.parent
    cfg = json.loads(cfg_path.read_text())
    out = base / "salida"
    out.mkdir(exist_ok=True)
    total = cfg.get("total_puntos") or len(cfg["slides"])
    for i, s in enumerate(cfg["slides"]):
        c = fondo()
        contenido(c, base / s["archivo"], s["contenido"])
        encabezado(c, cfg["usuario"], base / cfg["perfil"])
        pie(c, i, total)
        dest = out / f"slide_{i + 1:02d}.png"
        c.save(dest, optimize=True)
        print("OK", dest)


if __name__ == "__main__":
    main()
