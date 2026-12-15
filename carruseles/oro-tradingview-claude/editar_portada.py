"""Portada "¿Cómo saber la dirección del oro con TradingView y Claude?"

1) Cambia "¿CÓMO USAR" por "¿CÓMO SABER" (misma fuente: Raleway Bold, mismo tamaño).
2) Reemplaza el "y Claude" de pastilla naranja plana por una version mas cuidada.

Uso: python3 editar_portada.py [pastilla|logo|neon|todas]
Salida: salida/portada_<variante>.png (1080x1350) y salida/comparacion.png
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = Path(__file__).parent
FUENTES = BASE.parent.parent / "fuentes"
RALEWAY = str(FUENTES / "Raleway-Bold.ttf")
INTER_XB = "/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf"
S = 4
NARANJA_CLAUDE = (217, 119, 87)       # color de marca de Claude
NAR_A, NAR_B = (255, 152, 74), (226, 86, 22)


# ----------------------------------------------------------------------
def rellenar(img, mascara, sigma=28):
    """Borra lo que marca la mascara rellenando con el fondo de alrededor
    (desenfoque normalizado) + un poco de grano para que no quede liso."""
    import cv2
    a = np.asarray(img).astype(np.float32)
    m = np.asarray(mascara).astype(np.float32) / 255.0
    # solo se usa fondo oscuro (no la caja blanca ni otros textos) para estimar el relleno
    oscuro = (a.mean(2) < 60).astype(np.float32)
    keep = (1.0 - m) * oscuro
    acc = cv2.GaussianBlur(a * keep[..., None], (0, 0), sigma)
    den = cv2.GaussianBlur(keep, (0, 0), sigma)
    bg = acc / np.maximum(den[..., None], 1e-3)
    rng = np.random.default_rng(1)
    bg += rng.normal(0, 1.2, bg.shape)
    out = a * (1 - m[..., None]) + bg * m[..., None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def texto_tracking(d, xy, texto, fuente, fill, track):
    x, y = xy
    for i, ch in enumerate(texto):
        d.text((x, y), ch, font=fuente, fill=fill)
        x += fuente.getlength(texto[: i + 1]) - fuente.getlength(texto[:i]) + track


def ancho_tracking(texto, fuente, track):
    return fuente.getlength(texto) + track * (len(texto) - 1)


def estrella_claude(tam, color, semilla=7):
    """Logo tipo 'starburst' de Claude: rayos afinados de largo irregular."""
    rng = np.random.default_rng(semilla)
    T = tam * S
    im = Image.new("L", (T, T), 0)
    d = ImageDraw.Draw(im)
    c = T / 2
    n = 12
    for k in range(n):
        ang = 2 * math.pi * k / n + rng.uniform(-0.09, 0.09) + 0.13
        largo = c * rng.uniform(0.78, 1.0)
        w0, w1 = T * 0.075, T * 0.042
        ux, uy = math.cos(ang), math.sin(ang)
        px, py = -uy, ux
        r0 = T * 0.06
        pts = [(c + ux * r0 + px * w0, c + uy * r0 + py * w0),
               (c + ux * largo + px * w1, c + uy * largo + py * w1),
               (c + ux * largo - px * w1, c + uy * largo - py * w1),
               (c + ux * r0 - px * w0, c + uy * r0 - py * w0)]
        d.polygon(pts, fill=255)
        ex, ey = c + ux * largo, c + uy * largo
        d.ellipse([ex - w1, ey - w1, ex + w1, ey + w1], fill=255)
    d.ellipse([c - T * 0.09, c - T * 0.09, c + T * 0.09, c + T * 0.09], fill=255)
    a = im.resize((tam, tam), Image.LANCZOS)
    out = Image.new("RGBA", (tam, tam), color + (0,))
    out.putalpha(a)
    return out


def degradado_h(w, h, c0, c1):
    """Degradado diagonal: arriba a la izquierda c0, abajo a la derecha c1."""
    gx = np.linspace(0, 1, w)[None, :]
    gy = np.linspace(0, 1, h)[:, None]
    g = (0.45 * gx + 0.55 * gy)[..., None]
    arr = np.array(c0)[None, None, :] * (1 - g) + np.array(c1)[None, None, :] * g
    return Image.fromarray(arr.astype(np.uint8), "RGB")


def glow(capa_alpha, color, radio, fuerza):
    a = capa_alpha.filter(ImageFilter.GaussianBlur(radio))
    a = a.point(lambda v: min(255, int(v * fuerza)))
    g = Image.new("RGBA", capa_alpha.size, color + (0,))
    g.putalpha(a)
    return g


# ----------------------------------------------------------------------
def base_editada():
    im = Image.open(BASE / "originales/portada.webp").convert("RGB")
    W, H = im.size
    a = np.asarray(im).astype(int)
    L = a.mean(2)

    # --- mascara: titulo "¿CÓMO USAR" (solo la linea de arriba de la caja blanca)
    m = np.zeros((H, W), np.uint8)
    reg = (slice(80, 174), slice(40, 640))
    m[reg] = (L[reg] > 70).astype(np.uint8) * 255
    # --- mascara: "y" + pastilla naranja de Claude
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    zona = np.zeros((H, W), bool)
    zona[630:722, 735:1105] = True
    blanco = (r > 120) & (g > 120) & (b > 120)
    naranja = (r > 150) & (g > 60) & (b < 110) & (r > g + 40)
    m[zona & (blanco | naranja)] = 255
    m[632:716, 808:1100] = 255                       # caja completa de la pastilla
    mask = Image.fromarray(m).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(2))
    im = rellenar(im, mask)

    # --- nuevo titulo, Raleway Bold con el mismo cuerpo y tracking del original
    capa = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    f = ImageFont.truetype(RALEWAY, round(73.2 * S))
    track = -1.9 * S
    # alinear el tope de las mayusculas con el original (y=100) y el "¿" con x=59
    top = f.getbbox("C")[1]
    x0 = 59 * S - f.getbbox("¿")[0]
    texto_tracking(d, (x0, 100 * S - top), "¿CÓMO SABER", f, (255, 255, 255, 255), track)
    capa = capa.resize((W, H), Image.LANCZOS)
    im.paste(capa, (0, 0), capa)
    return im


def claude_bloque(im, variante):
    W, H = im.size
    capa = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    derecha = 1090                       # mismo borde derecho que "TradingView"
    cy = 670                             # centro vertical de la linea
    fy = ImageFont.truetype(RALEWAY, 64 * S)

    def poner_y(x_fin):
        wy = fy.getlength("y")
        bb = fy.getbbox("x")
        d.text((x_fin * S - wy, cy * S - (bb[1] + bb[3]) / 2), "y", font=fy, fill=(255, 255, 255, 255))

    if variante == "pastilla":
        # pastilla naranja degradada, logo + texto blancos, halo de neon
        ft = ImageFont.truetype(INTER_XB, 54 * S)
        txt = "Claude"
        icono = 44
        gap = 12
        tw = ft.getlength(txt) / S
        pad_x, h = 22, 76
        w = pad_x * 2 + icono + gap + tw
        x1 = derecha
        x0 = x1 - w
        y0, y1 = cy - h / 2, cy + h / 2
        # halo
        sil = Image.new("L", (W * S, H * S), 0)
        ImageDraw.Draw(sil).rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=18 * S, fill=255)
        sil_s = sil.resize((W, H), Image.LANCZOS)
        halo = Image.alpha_composite(glow(sil_s, (255, 120, 40), 26, 0.75), glow(sil_s, (255, 140, 60), 9, 0.5))
        im = Image.alpha_composite(im.convert("RGBA"), halo).convert("RGB")
        # cuerpo de la pastilla
        grad = degradado_h(int(w * S) + 2, int(h * S) + 2, NAR_A, NAR_B)
        capa.paste(grad, (int(x0 * S), int(y0 * S)), sil.crop((int(x0 * S), int(y0 * S),
                   int(x0 * S) + grad.width, int(y0 * S) + grad.height)))
        # brillo superior y filo de luz
        d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=18 * S,
                            outline=(255, 214, 170, 150), width=2 * S)
        # icono + texto
        ic = estrella_claude(icono * S, (255, 255, 255))
        capa.alpha_composite(ic, (int((x0 + pad_x) * S), int((cy - icono / 2) * S)))
        bb = ft.getbbox("C")
        tx = (x0 + pad_x + icono + gap) * S
        ty = cy * S - (bb[1] + bb[3]) / 2
        sombra = Image.new("RGBA", capa.size, (0, 0, 0, 0))
        ImageDraw.Draw(sombra).text((tx, ty + 2 * S), txt, font=ft, fill=(120, 40, 0, 110))
        capa.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(3 * S)))
        d.text((tx, ty), txt, font=ft, fill=(255, 255, 255, 255))
        poner_y(x0 - 16)

    elif variante == "logo":
        # misma logica que "TradingView": logo + palabra, en blanco, con resplandor naranja
        ft = ImageFont.truetype(INTER_XB, 60 * S)
        txt = "Claude"
        icono = 52
        gap = 12
        tw = ft.getlength(txt) / S
        x1 = derecha
        x0 = x1 - (icono + gap + tw)
        sil = Image.new("L", (W * S, H * S), 0)
        ds = ImageDraw.Draw(sil)
        bb = ft.getbbox("C")
        tx, ty = (x0 + icono + gap) * S, cy * S - (bb[1] + bb[3]) / 2
        ds.text((tx, ty), txt, font=ft, fill=255)
        ic = estrella_claude(icono * S, NARANJA_CLAUDE)
        sil.paste(255, (int(x0 * S), int((cy - icono / 2) * S)), ic.split()[3])
        sil_s = sil.resize((W, H), Image.LANCZOS)
        halo = glow(sil_s, (255, 120, 40), 18, 0.9)
        im = Image.alpha_composite(im.convert("RGBA"), halo).convert("RGB")
        icn = estrella_claude(icono * S, (255, 135, 75))
        capa.alpha_composite(icn, (int(x0 * S), int((cy - icono / 2) * S)))
        d.text((tx, ty), txt, font=ft, fill=(255, 255, 255, 255))
        poner_y(x0 - 18)

    elif variante == "neon":
        # pastilla oscura de vidrio con borde y letras naranja neon
        ft = ImageFont.truetype(INTER_XB, 54 * S)
        txt = "Claude"
        icono = 42
        gap = 12
        tw = ft.getlength(txt) / S
        pad_x, h = 22, 76
        w = pad_x * 2 + icono + gap + tw
        x1 = derecha
        x0 = x1 - w
        y0, y1 = cy - h / 2, cy + h / 2
        sil = Image.new("L", (W * S, H * S), 0)
        ds = ImageDraw.Draw(sil)
        ds.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=18 * S, outline=255, width=3 * S)
        bb = ft.getbbox("C")
        tx, ty = (x0 + pad_x + icono + gap) * S, cy * S - (bb[1] + bb[3]) / 2
        ds.text((tx, ty), txt, font=ft, fill=255)
        ic = estrella_claude(icono * S, (255, 140, 70))
        sil.paste(255, (int((x0 + pad_x) * S), int((cy - icono / 2) * S)), ic.split()[3])
        sil_s = sil.resize((W, H), Image.LANCZOS)
        fondo = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(fondo).rounded_rectangle([x0, y0, x1, y1], radius=18, fill=(10, 14, 10, 200))
        im = Image.alpha_composite(im.convert("RGBA"), fondo)
        im = Image.alpha_composite(im, glow(sil_s, (255, 110, 30), 16, 1.1))
        im = Image.alpha_composite(im, glow(sil_s, (255, 150, 70), 5, 0.9)).convert("RGB")
        d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=18 * S,
                            outline=(255, 170, 110, 255), width=3 * S)
        capa.alpha_composite(ic, (int((x0 + pad_x) * S), int((cy - icono / 2) * S)))
        d.text((tx, ty), txt, font=ft, fill=(255, 205, 160, 255))
        poner_y(x0 - 16)

    capa = capa.resize((W, H), Image.LANCZOS)
    im.paste(capa, (0, 0), capa)
    return im


def a_1080(im):
    w, h = im.size
    nh = round(h * 1080 / w)
    im = im.resize((1080, nh), Image.LANCZOS)
    return im.crop((0, 0, 1080, 1350))          # se recorta abajo (remera)


def main():
    pedidas = sys.argv[1:] or ["todas"]
    variantes = ["pastilla", "logo", "neon"] if "todas" in pedidas else pedidas
    out = BASE / "salida"
    out.mkdir(exist_ok=True)
    base = base_editada()
    hechas = []
    for v in variantes:
        img = a_1080(claude_bloque(base.copy(), v))
        img.save(out / f"portada_{v}.png", optimize=True)
        hechas.append(img)
        print("OK", out / f"portada_{v}.png")
    if len(hechas) > 1:
        tw = 540
        th = round(1350 * tw / 1080)
        comp = Image.new("RGB", (tw * len(hechas) + 20 * (len(hechas) - 1), th), "white")
        for i, h in enumerate(hechas):
            comp.paste(h.resize((tw, th), Image.LANCZOS), (i * (tw + 20), 0))
        comp.save(out / "comparacion.png", optimize=True)


if __name__ == "__main__":
    main()
