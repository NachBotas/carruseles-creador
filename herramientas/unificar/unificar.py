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
FUENTE_TITULO = "/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf"
AMARILLO_TEXTO = (242, 190, 10)

# Títulos (iguales en todos los pasos)
ETIQUETA_TAM, ETIQUETA_CY = 30, 196
PASTILLA = (17, 17, 20)
TITULO_TAM, TITULO_INTERLINEA, TITULO_TRACK = 72, 1.03, -0.035
TITULO_ANCHO = 900
TITULO_TOP_PASO, TITULO_TOP_CTA = 252, 178
SEPARACION = 34   # aire entre el título y la ilustración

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


def contenido(canvas, ruta, caja, zona=ZONA):
    im = Image.open(ruta).convert("RGB").crop(tuple(caja))
    alto = zona[1] - zona[0]
    k = min(W / im.width, alto / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    # máscara con bordes difuminados para que no se note la unión con el fondo
    m = Image.new("L", im.size, 0)
    pad = 24
    ImageDraw.Draw(m).rectangle((pad, pad, im.width - pad, im.height - pad), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(pad / 2))
    x = (W - im.width) // 2
    y = zona[0] + (alto - im.height) // 2
    canvas.paste(im, (x, y), m)


def ancho_texto(f, txt, track):
    return f.getlength(txt) + track * f.size * max(len(txt) - 1, 0)


def dibujar_linea(d, f, txt, cx, top, color, track):
    """Dibuja una línea centrada con tracking (respeta el kerning de la fuente)."""
    x0 = cx - ancho_texto(f, txt, track) / 2
    pos = []
    for i, ch in enumerate(txt):
        x = x0 + f.getlength(txt[:i]) + track * f.size * i
        d.text((x, top), ch, font=f, fill=color, anchor="ls")
        pos.append(x)
    return x0, pos


def partir(f, texto, ancho, track):
    lineas, actual = [], ""
    for p in texto.split():
        prueba = (actual + " " + p).strip()
        if ancho_texto(f, prueba, track) <= ancho or not actual:
            actual = prueba
        else:
            lineas.append(actual)
            actual = p
    lineas.append(actual)
    # balancear: evitar una última línea muy corta
    if len(lineas) > 1 and len(lineas[-1].split()) == 1:
        prev = lineas[-2].split()
        lineas[-2], lineas[-1] = " ".join(prev[:-1]), prev[-1] + " " + lineas[-1]
    return lineas


def titulo(canvas, texto, top, subrayar=None):
    """Escribe el título y devuelve la coordenada y donde termina."""
    capa = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    f = ImageFont.truetype(FUENTE_TITULO, TITULO_TAM * S)
    lineas = partir(f, texto, TITULO_ANCHO * S, TITULO_TRACK)
    paso = TITULO_TAM * TITULO_INTERLINEA * S
    base = top * S + f.getmetrics()[0]
    for i, ln in enumerate(lineas):
        y = base + i * paso
        x0, pos = dibujar_linea(d, f, ln, W * S / 2, y, TEXTO, TITULO_TRACK)
        if subrayar and ln.endswith(subrayar):
            k = len(ln) - len(subrayar)
            xa = pos[k]
            xb = x0 + ancho_texto(f, ln, TITULO_TRACK)
            yy = y + 0.2 * TITULO_TAM * S
            d.line([(xa, yy + 4 * S), ((xa + xb) / 2, yy), (xb, yy - 3 * S)],
                   fill=AMARILLO, width=int(7 * S), joint="curve")
    capa = capa.resize((W, H), Image.LANCZOS)
    canvas.paste(capa, (0, 0), capa)
    fin = top + f.getmetrics()[0] / S + (len(lineas) - 1) * TITULO_TAM * TITULO_INTERLINEA + f.getmetrics()[1] / S
    return fin + (14 if subrayar else 0)


def etiqueta(canvas, texto):
    capa = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    # pastilla negra con texto amarillo
    f = ImageFont.truetype(FUENTE_TITULO, ETIQUETA_TAM * S)
    texto = texto.upper()
    track = 0.04
    tw = ancho_texto(f, texto, track)
    pad_x, alto = 30 * S, 64 * S
    cx, cy = W * S / 2, ETIQUETA_CY * S
    caja = (cx - tw / 2 - pad_x, cy - alto / 2, cx + tw / 2 + pad_x, cy + alto / 2)
    # sombra suave
    sombra = Image.new("RGBA", capa.size, (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rounded_rectangle((caja[0], caja[1] + 8 * S, caja[2], caja[3] + 8 * S),
                                             radius=alto / 2, fill=(20, 20, 30, 60))
    capa.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(10 * S)))
    d.rounded_rectangle(caja, radius=alto / 2, fill=PASTILLA)
    asc, desc = f.getmetrics()
    dibujar_linea(d, f, texto, cx, cy + (asc - desc) / 2 - 1 * S, AMARILLO, track)
    capa = capa.resize((W, H), Image.LANCZOS)
    canvas.paste(capa, (0, 0), capa)


def main():
    if len(sys.argv) < 2:
        sys.exit("Uso: python3 unificar.py ruta/al/slides.json")
    cfg_path = Path(sys.argv[1])
    base = cfg_path.parent
    cfg = json.loads(cfg_path.read_text())
    out = base / "salida"
    out.mkdir(exist_ok=True)
    total = cfg.get("total_puntos") or len(cfg["slides"])
    for i, s in enumerate(cfg["slides"]):
        c = fondo()
        tipo = s.get("tipo", "original")
        if tipo == "paso":
            etiqueta(c, s["etiqueta"])
            fin = titulo(c, s["titulo"], TITULO_TOP_PASO, s.get("subrayar"))
            contenido(c, base / s["archivo"], s["contenido"], (round(fin + SEPARACION), ZONA[1]))
        elif tipo == "cta":
            fin = titulo(c, s["titulo"], TITULO_TOP_CTA)
            contenido(c, base / s["archivo"], s["contenido"], (round(fin + SEPARACION), ZONA[1]))
        else:
            contenido(c, base / s["archivo"], s["contenido"])
        encabezado(c, cfg["usuario"], base / cfg["perfil"])
        pie(c, i, total)
        dest = out / f"slide_{i + 1:02d}.png"
        c.save(dest, optimize=True)
        print("OK", dest)


if __name__ == "__main__":
    main()
