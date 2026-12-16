"""Carrusel "Sistema C3" (acumulacion, manipulacion, expansion) en XAU/USD 15m.

Estilo: el de @janbasx (fondo negro texturado, titulos blancos apretados, numero de
paso en color e italica, slide de corte a color) pero en VERDE, coherente con la portada.
Velas con herramientas/velas (tema oscuro: alcista verde, bajista blanca).

Uso: python3 slides.py   ->  salida/slide_02.png ... slide_08.png
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = Path(__file__).parent
RAIZ = BASE.parent.parent
sys.path.insert(0, str(RAIZ / "herramientas/velas"))
from velas import Grafico, Vela, puente, S as SV  # noqa: E402

W, H = 1080, 1350
S = 2                                   # supersampling del texto
INTER = "/usr/share/fonts/opentype/inter/"
F_TIT = INTER + "InterDisplay-Black.otf"
F_BOLD = INTER + "Inter-Bold.otf"
F_MED = INTER + "Inter-Medium.otf"
F_SEMI = INTER + "Inter-SemiBold.otf"
VERDE = (34, 214, 100)
VERDE_OSC = (8, 120, 52)
ROJO = (255, 77, 77)
BLANCO = (255, 255, 255)
GRIS = (150, 156, 152)
USUARIO = "@alanmiqueas.tt"
AZUL_IG = (0, 149, 246)          # tilde de verificado de Instagram


# ----------------------------------------------------------------------
# Fondos
# ----------------------------------------------------------------------
def _ruido(w, h, escala, semilla):
    rng = np.random.default_rng(semilla)
    n = rng.random((max(2, h // escala), max(2, w // escala)))
    return np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC),
                      dtype=np.float32) / 255.0


def fondo_negro(semilla=1):
    """Negro con textura tipo papel/grunge y resplandor verde abajo."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    base = np.zeros((H, W, 3), np.float32) + np.array([13, 15, 13], np.float32)
    tex = (_ruido(W, H, 3, semilla) - 0.5) * 7 + (_ruido(W, H, 40, semilla + 1) - 0.5) * 9
    base += tex[..., None]
    # resplandor verde en la parte de abajo
    d = np.hypot((xx - W * 0.5) / (W * 0.85), (yy - H * 1.08) / (H * 0.42))
    glow = np.clip(1 - d, 0, 1) ** 1.8
    base += glow[..., None] * np.array([0, 120, 45], np.float32) * 0.85
    # vineta
    v = np.hypot((xx - W / 2) / W, (yy - H / 2) / H)
    base *= (1 - np.clip(v - 0.35, 0, 1) * 0.7)[..., None]
    base += np.random.default_rng(semilla + 2).normal(0, 2.2, base.shape)
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))


def fondo_verde(semilla=3):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    c0, c1 = np.array([30, 190, 88], np.float32), np.array([8, 105, 45], np.float32)
    d = np.clip(np.hypot((xx - W * 0.5) / W, (yy - H * 0.42) / H) * 1.6, 0, 1)[..., None]
    base = c0 * (1 - d) + c1 * d
    base += ((_ruido(W, H, 3, semilla) - 0.5) * 8)[..., None]
    base += np.random.default_rng(semilla).normal(0, 2, base.shape)
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))


# ----------------------------------------------------------------------
# Texto
# ----------------------------------------------------------------------
class Lienzo:
    """Capa de texto a 2x que despues se pega sobre la imagen."""

    def __init__(self):
        self.capa = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.capa)

    def f(self, ruta, tam):
        return ImageFont.truetype(ruta, round(tam * S))

    def ancho(self, txt, fuente, track=0):
        k = sum(KERN.get((a, b), 0) for a, b in zip(txt, txt[1:])) * fuente.size
        return fuente.getlength(txt) + track * max(0, len(txt) - 1) + k

    def escribir(self, x, y, txt, fuente, color, track=0, italica=False):
        """x, y en px de 1080. y = tope de las mayusculas."""
        top = fuente.getbbox("H")[1]
        if italica:
            w = int(self.ancho(txt, fuente, track) + fuente.size)
            h = int(fuente.size * 1.4)
            tmp = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            dt = ImageDraw.Draw(tmp)
            xx = fuente.size * 0.12
            for i, ch in enumerate(txt):
                dt.text((xx, 0), ch, font=fuente, fill=color)
                xx += fuente.getlength(txt[: i + 1]) - fuente.getlength(txt[:i]) + track
            k = 0.2
            tmp = tmp.transform(tmp.size, Image.AFFINE, (1, k, -k * top * 1.0 - k * 0, 0, 1, 0),
                                Image.BICUBIC)
            self.capa.alpha_composite(tmp, (int(x * S - fuente.size * 0.12), int(y * S - top)))
            return
        xx = x * S
        for i, ch in enumerate(txt):
            self.d.text((xx, y * S - top), ch, font=fuente, fill=color)
            xx += fuente.getlength(txt[: i + 1]) - fuente.getlength(txt[:i]) + track
            if i + 1 < len(txt):
                xx += KERN.get((ch, txt[i + 1]), 0) * fuente.size

    def titulo(self, lineas, y, tam=118, numero=None, color_num=VERDE, centro=W / 2):
        """lineas: lista de strings. Palabras entre [] van en verde.
        numero: 'C1/' etc, va pegado antes de la primera linea en italica."""
        def medir(tam):
            f = self.f(F_TIT, tam)
            tr = -0.03 * tam * S
            mx = 0
            for k, linea in enumerate(lineas):
                w = sum(self.ancho(p, f, tr) for p, _ in _partes(linea)) / S
                if numero and k == 0:
                    w += self.ancho(numero, f, tr) / S + 4 + tam * 0.1
                mx = max(mx, w)
            return mx
        while medir(tam) > 950:
            tam -= 2
        f = self.f(F_TIT, tam)
        track = -0.03 * tam * S
        alto = tam * 0.88
        for k, linea in enumerate(lineas):
            partes = _partes(linea)
            wn = 0
            if numero and k == 0:
                fn = self.f(F_TIT, tam)
                wn = self.ancho(numero, fn, track) / S + 4 + tam * 0.1
            total = wn + sum(self.ancho(p, f, track) for p, _ in partes) / S
            x = centro - total / 2
            if numero and k == 0:
                self.escribir(x, y, numero, self.f(F_TIT, tam), color_num + (255,), track, italica=True)
                x += wn
            for p, verde in partes:
                self.escribir(x, y, p, f, (VERDE if verde else BLANCO) + (255,), track)
                x += self.ancho(p, f, track) / S
            y += alto
        return y

    def parrafo(self, txt, y, tam=34, ancho_max=880, centro=W / 2, color=(225, 230, 226),
                interlinea=1.32):
        """Texto centrado. **negrita** en blanco puro."""
        fm, fb = self.f(F_MED, tam), self.f(F_BOLD, tam)
        palabras = []
        for seg, neg in _partes(txt, "**"):
            for pal in seg.split(" "):
                if pal:
                    palabras.append((pal, neg))
        esp = fm.getlength(" ")

        def cortar(lim):
            lineas, actual, w = [], [], 0
            for pal, neg in palabras:
                pw = (fb if neg else fm).getlength(pal)
                if actual and (w + esp + pw) / S > lim:
                    lineas.append(actual)
                    actual, w = [], 0
                w += (esp if actual else 0) + pw
                actual.append((pal, neg))
            if actual:
                lineas.append(actual)
            return lineas
        lineas = cortar(ancho_max)
        n = len(lineas)
        lim = ancho_max
        while lim > 300 and len(cortar(lim - 10)) == n:   # mismo n de lineas, mas parejas
            lim -= 10
        lineas = cortar(lim)
        for ln in lineas:
            tw = sum((fb if n else fm).getlength(p) for p, n in ln) + esp * (len(ln) - 1)
            x = centro * S - tw / 2
            for p, n in ln:
                fnt = fb if n else fm
                self.d.text((x, y * S - fm.getbbox("H")[1]), p, font=fnt,
                            fill=(BLANCO if n else color) + (255,))
                x += fnt.getlength(p) + esp
            y += tam * interlinea
        return y

    def pastilla(self, x, y, txt, tam=22, fondo=(255, 255, 255, 235), color=(10, 12, 10),
                 ancla="izq", radio=None):
        f = self.f(F_BOLD, tam)
        tw = f.getlength(txt) / S
        ph, pw = tam * 1.75, tw + tam * 1.3
        if ancla == "centro":
            x -= pw / 2
        elif ancla == "der":
            x -= pw
        r = radio if radio is not None else ph / 2
        self.d.rounded_rectangle([x * S, y * S, (x + pw) * S, (y + ph) * S], radius=r * S, fill=fondo)
        bb = f.getbbox("H")
        self.d.text(((x + tam * 0.65) * S, (y + ph / 2) * S - (bb[1] + bb[3]) / 2), txt,
                    font=f, fill=color + (255,) if len(color) == 3 else color)
        return x, y, pw, ph

    def pie(self, flecha=True):
        f = self.f(F_SEMI, 26)
        y = 1284
        self.d.text((60 * S, y * S - f.getbbox("H")[1]), USUARIO, font=f, fill=(255, 255, 255, 215))
        tam = 26
        tl = tilde(tam * S)
        x = 60 * S + f.getlength(USUARIO) + 9 * S
        cap = f.getbbox("H")
        self.capa.alpha_composite(tl, (int(x), int(y * S + (cap[3] - cap[1]) / 2 - tl.height / 2)))
        if flecha:
            y = 1295
            self.d.line([(966 * S, y * S), (1016 * S, y * S)], fill=(255, 255, 255, 170), width=3 * S)
            self.d.line([(1002 * S, (y - 12) * S), (1017 * S, y * S), (1002 * S, (y + 12) * S)],
                        fill=(255, 255, 255, 170), width=3 * S, joint="curve")

    def pegar(self, img):
        c = self.capa.resize((W, H), Image.LANCZOS)
        img = img.convert("RGBA")
        img.alpha_composite(c)
        return img.convert("RGB")


# pares que en mayusculas apretadas quedan con hueco (el render no aplica kerning)
KERN = {("L", "T"): -0.075, ("L", "Y"): -0.08, ("L", "V"): -0.07, ("T", "A"): -0.045,
        ("A", "T"): -0.04, ("A", "V"): -0.04, ("V", "A"): -0.04, ("P", "A"): -0.03,
        ("Y", "A"): -0.04, ("A", "Y"): -0.04}


def tilde(tam):
    """Tilde azul de cuenta verificada (borde ondulado + check blanco)."""
    big = tam * 2
    im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c, n = big / 2, 12
    pts = []
    for i in range(n * 2):
        r = big * (0.5 if i % 2 == 0 else 0.43)
        a = math.pi * i / n - math.pi / 2
        pts.append((c + r * math.cos(a), c + r * math.sin(a)))
    d.polygon(pts, fill=AZUL_IG + (255,))
    d.ellipse((big * 0.08, big * 0.08, big * 0.92, big * 0.92), fill=AZUL_IG + (255,))
    d.line([(big * 0.3, big * 0.52), (big * 0.44, big * 0.65), (big * 0.7, big * 0.38)],
           fill=(255, 255, 255, 255), width=int(big * 0.1), joint="curve")
    return im.resize((tam, tam), Image.LANCZOS)


def _partes(txt, marca=None):
    """Separa 'hola [C3] chau' -> [('hola ', False), ('C3', True), (' chau', False)]."""
    out = []
    if marca == "**":
        trozos = txt.split("**")
        return [(t, i % 2 == 1) for i, t in enumerate(trozos) if t]
    buf, verde = "", False
    for ch in txt:
        if ch in "[]":
            if buf:
                out.append((buf, verde))
            buf, verde = "", ch == "["
        else:
            buf += ch
    if buf:
        out.append((buf, verde))
    return out


# ----------------------------------------------------------------------
# Datos: una sesion de NY en 15m con el patron C3 (compra)
# ----------------------------------------------------------------------
U = 2.4            # dolares por unidad
BASE_P = 2641.0


# Precio simulado tick a tick (velas.puente): las mechas salen solas, como en un grafico real.
# Unidades: 1 = U dolares. t = numero de vela (10.5 = mitad de la vela 10).
ANCLAS = [
    # previa: viene bajando
    (0, 7.4), (1.45, 7.6), (2.6, 5.4), (3.7, 4.6), (4.35, 3.6),
    # 1) ACUMULACION (velas 4-17): lateral entre ~1 y ~4; los giros caen a mitad de vela
    (5.55, 1.3, 0.55), (6.4, 2.6, 0.5), (7.3, 3.8, 0.55), (8.55, 1.6, 0.55), (9.7, 3.4, 0.55),
    (11.35, 1.2, 0.55), (12.5, 3.6, 0.55), (13.45, 2.4, 0.5), (14.3, 1.5, 0.55), (15.6, 3.4, 0.55),
    (16.7, 2.2, 0.5), (17.55, 2.6, 0.5),
    # 2) MANIPULACION (velas 18-20): rompe el minimo y vuelve; mecha larga abajo
    (18.6, 0.5, 0.55), (19.55, -2.5, 0.6), (19.95, -0.7, 0.5), (20.5, 0.3, 0.5), (21.1, 1.9, 0.45),
    # 3) EXPANSION (velas 21-38): sube fuerte con retrocesos
    (22.4, 4.6, 0.7), (23.6, 3.9, 0.6), (25.35, 6.9, 0.7), (26.5, 5.9, 0.6),
    (28.4, 9.0, 0.75), (29.45, 8.1, 0.6), (31.4, 11.1, 0.75), (32.6, 10.2, 0.6), (34.3, 12.6, 0.75),
    (35.4, 11.7, 0.6), (37.3, 13.7, 0.7), (38.4, 13.1, 0.6), (39.0, 13.6, 0.6),
]
SEMILLA = 6


VOL = 1.75          # ruido dentro de cada vela (mas alto = mas mecha)


def sesion():
    anclas = [(a[0], a[1], (a[2] if len(a) > 2 else 0.5) * VOL) for a in ANCLAS]
    return puente(anclas, ticks=40, semilla=SEMILLA)


DATOS = sesion()
N = len(DATOS)
I_ACU = range(4, 18)
I_MAN = (18, 19, 20)
I_EXP = range(21, N)
RANGO = (min(DATOS[i].l for i in I_ACU), max(DATOS[i].h for i in I_ACU))
I_BARRIDA = min(I_MAN, key=lambda i: DATOS[i].l)
ENTRADA = DATOS[20].c                                  # cierra de nuevo adentro del rango
STOP = DATOS[I_BARRIDA].l - 0.35                       # debajo de la trampa
TP = ENTRADA + 2 * (ENTRADA - STOP)                    # 2 a 1
I_TP = next(i for i in I_EXP if DATOS[i].h >= TP)
RANGO_Y = (min(v.l for v in DATOS) - 1.2, max(v.h for v in DATOS) + 1.0)


def precio(u):
    return BASE_P + u * U


# ----------------------------------------------------------------------
# Grafico sobre fondo negro
# ----------------------------------------------------------------------
CAJA = (70, 560, 940, 1170)      # zona de velas (deja lugar a la escala de precios)


def grafico(fondo, apagadas=(), caja=CAJA, rango=RANGO_Y):
    g = Grafico(W, H, fondo=fondo, tema="oscuro")
    x0, y0, x1, y1 = caja
    datos = DATOS
    paso = (x1 - x0) / len(datos)
    g._escala = (rango[0], rango[1], y0, y1)
    # grilla tenue y escala de precios a la derecha, como TradingView
    capa = Image.new("RGBA", g.img.size, (0, 0, 0, 0))
    dc = ImageDraw.Draw(capa)
    fp = ImageFont.truetype(F_MED, 17 * SV)
    p0 = math.ceil(precio(rango[0]) / 5) * 5
    p = p0
    while p < precio(rango[1]):
        u = (p - BASE_P) / U
        y = g._y(u)
        if y0 + 10 < y < y1 - 6:
            dc.line([(x0 - 30) * SV, y * SV, (x1 + 8) * SV, y * SV], fill=(255, 255, 255, 14), width=SV)
            dc.text(((x1 + 18) * SV, y * SV - 11 * SV), f"{p:,.0f}".replace(",", "."), font=fp,
                    fill=(255, 255, 255, 80))
        p += 5
    for k in range(0, len(datos), 4):
        xv = x0 + paso * (k + 0.5)
        dc.line([xv * SV, (y0 - 20) * SV, xv * SV, (y1 + 10) * SV], fill=(255, 255, 255, 9), width=SV)
    g.img = Image.alpha_composite(g.img.convert("RGBA"), capa).convert("RGB")
    g.d = ImageDraw.Draw(g.img)
    g.velas(datos, caja, paso=paso, ancho=paso * 0.7, borde=1.6, rango=rango, apagadas=set(apagadas))
    return g


def capa_g(g):
    c = Image.new("RGBA", g.img.size, (0, 0, 0, 0))
    return c, ImageDraw.Draw(c)


def unir(g, c):
    g.img = Image.alpha_composite(g.img.convert("RGBA"), c).convert("RGB")
    g.d = ImageDraw.Draw(g.img)


def caja_rango(g, i0, i1, etiqueta=True, color=(255, 255, 255)):
    c, d = capa_g(g)
    xa, xb = g.x(i0) - g._paso * 0.5, g.x(i1) + g._paso * 0.5
    ya, yb = g._y(RANGO[1]), g._y(RANGO[0])
    d.rectangle([xa * SV, ya * SV, xb * SV, yb * SV], fill=color + (22,))
    for yy in (ya, yb):
        _punteada(d, (xa, yy), (g.x(N - 1) + g._paso * 0.5, yy), color + (150,), 2)
    d.rectangle([xa * SV, ya * SV, xb * SV, yb * SV], outline=color + (200,), width=2 * SV)
    unir(g, c)
    return xa, xb, ya, yb


def _punteada(d, a, b, color, grosor=2, guion=10, hueco=8):
    (xa, ya), (xb, yb) = a, b
    largo = math.hypot(xb - xa, yb - ya)
    ux, uy = (xb - xa) / largo, (yb - ya) / largo
    t = 0
    while t < largo:
        e = min(t + guion, largo)
        d.line([(xa + ux * t) * SV, (ya + uy * t) * SV, (xa + ux * e) * SV, (ya + uy * e) * SV],
               fill=color, width=int(grosor * SV))
        t += guion + hueco


def circulo(g, cx, cy, r, color=ROJO, grosor=4):
    c, d = capa_g(g)
    d.ellipse([(cx - r) * SV, (cy - r) * SV, (cx + r) * SV, (cy + r) * SV], outline=color + (255,),
              width=grosor * SV)
    unir(g, c)


def posicion(g, ia, ib, entrada=ENTRADA, stop=STOP, tp=TP):
    c, d = capa_g(g)
    xa, xb = g.x(ia) - g._paso * 0.4, g.x(ib) + g._paso * 0.5
    ye, ys, yt = g._y(entrada), g._y(stop), g._y(tp)
    d.rectangle([xa * SV, yt * SV, xb * SV, ye * SV], fill=VERDE + (52,))
    d.rectangle([xa * SV, ye * SV, xb * SV, ys * SV], fill=ROJO + (46,))
    d.line([xa * SV, ye * SV, xb * SV, ye * SV], fill=(255, 255, 255, 200), width=2 * SV)
    unir(g, c)
    return xa, xb, ye, ys, yt


def flecha(g, a, b, color=VERDE, grosor=5, punta=22):
    c, d = capa_g(g)
    (xa, ya), (xb, yb) = a, b
    d.line([xa * SV, ya * SV, xb * SV, yb * SV], fill=color + (255,), width=grosor * SV)
    ang = math.atan2(yb - ya, xb - xa)
    for s in (+1, -1):
        d.line([xb * SV, yb * SV, (xb - punta * math.cos(ang + s * 0.5)) * SV,
                (yb - punta * math.sin(ang + s * 0.5)) * SV], fill=color + (255,), width=grosor * SV)
    unir(g, c)


def a_1080(g):
    return g.img.resize((W, H), Image.LANCZOS)


def encabezado_grafico(t, x, y):
    """Rotulo tipo TradingView: 'XAU/USD · 15m · Sesion NY'."""
    f = t.f(F_SEMI, 21)
    t.d.ellipse([(x) * S, (y + 3) * S, (x + 14) * S, (y + 17) * S], fill=(242, 190, 40, 255))
    t.d.text(((x + 24) * S, y * S - f.getbbox("H")[1] + 4 * S), "XAU/USD · 15m · Sesión Nueva York",
             font=f, fill=(255, 255, 255, 170))


# ----------------------------------------------------------------------
# Slides
# ----------------------------------------------------------------------
def slide_c3():
    """Solo aplico el sistema C3: las 3 confirmaciones + take profit."""
    g = grafico(fondo_negro(2), caja=(70, 600, 940, 1170))
    xa, xb, ya, yb = caja_rango(g, I_ACU[0], I_ACU[-1])
    posicion(g, 21, I_TP)
    yl = g._y(DATOS[I_BARRIDA].l)
    circulo(g, g.x(I_BARRIDA), yl - 6, 30)
    t = Lienzo()
    y = t.titulo(["SOLO APLICO", "EL SISTEMA [C3]"], 128, tam=124)
    t.parrafo("Un patrón de mercado de solo **3 confirmaciones.** Estrategia **mecánica:** "
              "si se cumplen las 3, entro. Si no, no opero.", y + 34, tam=33)
    encabezado_grafico(t, 72, 560)
    # numeritos de cada confirmacion
    for n, (cx, cy) in enumerate([((xa + xb) / 2, ya - 40), (g.x(I_BARRIDA), yl + 62),
                                  ((g.x(21) + g.x(I_TP)) / 2 + 40, g._y(ENTRADA) - 40)], 1):
        t.d.ellipse([(cx - 21) * S, (cy - 21) * S, (cx + 21) * S, (cy + 21) * S],
                    fill=(255, 255, 255, 255) if n < 3 else VERDE + (255,))
        f = t.f(F_TIT, 24)
        bb = f.getbbox(str(n))
        t.d.text((cx * S - (bb[0] + bb[2]) / 2, cy * S - (bb[1] + bb[3]) / 2), str(n), font=f,
                 fill=(10, 12, 10, 255))
    t.pastilla(g.x(21) - g._paso * 0.4, g._y(TP) - 50, "TAKE PROFIT  +2R", tam=21,
               fondo=VERDE + (255,), color=(6, 30, 14))
    t.pie()
    return t.pegar(a_1080(g))


RESULTADOS = [
    ["ftmo_reward_jul.png", "the5ers_jul.png", "ftmo_overall_jul.png"],
    ["orion_jun.png", "7fund_ago.jpg"],
    ["neomaaa_sep.jpg", "usdt_jul.png"],
]


# zonas con montos de dinero (coordenadas de la imagen original) que se tapan con desenfoque
# Zona del monto en cada certificado: se tapa SOLO el símbolo "$" con un cartel rojo bien
# evidente. La plata se tiene que ver.
SIN_DOLAR = {
    "ftmo_reward_jul.png": (115, 805, 710, 935),
    "ftmo_overall_jul.png": (125, 810, 710, 940),
    "7fund_ago.jpg": (130, 460, 545, 580),
    "orion_jun.png": (220, 515, 720, 640),
    "neomaaa_sep.jpg": [(590, 495, 1175, 600), (728, 598, 1010, 622, 3)],   # monto + letra chica
}


def _sin_dolar(im, cajas):
    """Tapa el primer glifo ($) de cada monto con un cartel rojo."""
    if not cajas:
        return im
    if isinstance(cajas, tuple):
        cajas = [cajas]
    for caja in cajas:
        im = _sin_dolar_uno(im, *caja)
    return im


def _sin_dolar_uno(im, x0, y0, x1, y1, minimo=10):
    a = np.asarray(im).copy()
    z = a[y0:y1, x0:x1].astype(int)
    bg = np.median(z[:, -8:].reshape(-1, 3), axis=0)
    col = (np.abs(z - bg).sum(2) > (90 if minimo >= 10 else 150)).sum(0) > 0
    runs, s = [], None
    for i, v in enumerate(col):
        if v and s is None:
            s = i
        if not v and s is not None:
            if i - s >= minimo:
                runs.append((s, i))
            s = None
    if len(runs) < 2:
        return im
    d0, d1 = runs[0]
    filas = np.where((np.abs(z[:, d0:d1] - bg).sum(2) > 90).any(1))[0]
    if not len(filas):
        return im
    t0, t1 = int(filas[0]), int(filas[-1])
    pad = max(3, round((t1 - t0) * 0.08))
    return _cartel(im, x0 + d0 - pad, y0 + t0 - pad, x0 + d1 + pad, y0 + t1 + pad)


# Letras de "USD"/"USDT" que también van tapadas (coordenadas en la imagen original).
CARTELES = {
    "usdt_jul.png": [(848, 310, 1032, 388), (735, 426, 841, 469)],   # U[SDT] en monto y subtítulo
    "the5ers_jul.png": [(543, 811, 596, 885)],                        # US[D]
}


def _cartel(im, x_a, y_a, x_b, y_b, pad=None):
    """Cartel rojo redondeado bien visible sobre un rectángulo."""
    if pad is None:
        pad = max(3, round((y_b - y_a) * 0.08))
    x_a, y_a, x_b, y_b = x_a - pad, y_a - pad, x_b + pad, y_b + pad
    k = 4
    capa = Image.new("RGBA", ((x_b - x_a) * k, (y_b - y_a) * k), (0, 0, 0, 0))
    r = min(x_b - x_a, y_b - y_a) * 0.22 * k
    ImageDraw.Draw(capa).rounded_rectangle([0, 0, capa.width - 1, capa.height - 1], radius=r,
                                           fill=(229, 37, 42, 255))
    capa = capa.resize((x_b - x_a, y_b - y_a), Image.LANCZOS)
    im = im.convert("RGBA")
    im.alpha_composite(capa, (x_a, y_a))
    return im.convert("RGB")


def _tarjeta(ruta, w, h, radio=14):
    """Imagen recortada a w x h con esquinas redondeadas y borde sutil."""
    im = _sin_dolar(Image.open(ruta).convert("RGB"), SIN_DOLAR.get(Path(ruta).name))
    for caja in CARTELES.get(Path(ruta).name, []):
        im = _cartel(im, *caja)
    k = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    x0, y0 = (im.width - w) // 2, (im.height - h) // 2
    im = im.crop((x0, y0, x0 + w, y0 + h))
    m = Image.new("L", (w * 4, h * 4), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * 4 - 1, h * 4 - 1], radius=radio * 4, fill=255)
    m = m.resize((w, h), Image.LANCZOS)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(im, (0, 0), m)
    borde = Image.new("RGBA", (w * 4, h * 4), (0, 0, 0, 0))
    ImageDraw.Draw(borde).rounded_rectangle([0, 0, w * 4 - 1, h * 4 - 1], radius=radio * 4,
                                            outline=(255, 255, 255, 40), width=6)
    out.alpha_composite(borde.resize((w, h), Image.LANCZOS))
    return out


def slide_resultados():
    """Antes de mostrarte la estrategia, mis resultados (certificados de fondeo)."""
    img = fondo_negro(9).convert("RGBA")
    carpeta = BASE / "originales/resultados"
    gap, top, alto_disp = 16, 400, 830
    # filas justificadas: cada fila ocupa el mismo ancho, alto segun proporciones
    props = [[Image.open(carpeta / f).width / Image.open(carpeta / f).height for f in fila]
             for fila in RESULTADOS]

    def alto_total(ancho):
        return sum((ancho - gap * (len(p) - 1)) / sum(p) for p in props) + gap * (len(props) - 1)
    ancho = 960
    while alto_total(ancho) > alto_disp:
        ancho -= 4
    x_ini = (W - ancho) / 2
    # resplandor verde detras del collage
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).rounded_rectangle([x_ini + 40, top + 40, x_ini + ancho - 40, top + alto_disp - 40],
                                           radius=60, fill=110)
    glow = glow.filter(ImageFilter.GaussianBlur(70))
    capa = Image.new("RGBA", (W, H), (20, 200, 90, 0))
    capa.putalpha(glow)
    img.alpha_composite(capa)
    y = top
    for fila, p in zip(RESULTADOS, props):
        h = (ancho - gap * (len(p) - 1)) / sum(p)
        x = x_ini
        for f, r in zip(fila, p):
            w = r * h
            tj = _tarjeta(carpeta / f, round(w), round(h))
            sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(sombra).rounded_rectangle([x, y + 8, x + w, y + h + 8], radius=14,
                                                     fill=(0, 0, 0, 150))
            img.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(10)))
            img.alpha_composite(tj, (round(x), round(y)))
            x += w + gap
        y += h + gap
    t = Lienzo()
    yt = t.titulo(["ANTES DE MOSTRARTE", "LA ESTRATEGIA, QUIERO", "QUE VEAS MIS [RESULTADOS]"], 112, tam=84)
    t.parrafo("Retiros reales de **5 empresas de fondeo.**", yt + 22, tam=32)
    t.pie()
    return t.pegar(img.convert("RGB"))


def slide_15m():
    g = grafico(fondo_negro(3))
    # franja de la sesion de NY
    c, d = capa_g(g)
    xa = g.x(I_ACU[0]) - g._paso * 0.5
    d.rectangle([xa * SV, 540 * SV, (g.x(N - 1) + g._paso * 0.5) * SV, 1190 * SV], fill=(255, 255, 255, 10))
    _punteada(d, (xa, 540), (xa, 1190), (255, 255, 255, 120), 2)
    unir(g, c)
    t = Lienzo()
    y = t.titulo(["SOLO VELAS DE", "15 MINUTOS"], 128, tam=124, numero="1/")
    t.parrafo("En la apertura de **Nueva York.** También funciona en la sesión de **Asia.** "
              "Nada de mirar 10 temporalidades.", y + 34, tam=33)
    encabezado_grafico(t, 72, 500)
    t.pastilla(xa + 12, 556, "APERTURA NY  ·  15m", tam=20, fondo=(255, 255, 255, 235))
    t.pie()
    return t.pegar(a_1080(g))


def slide_acumulacion():
    g = grafico(fondo_negro(4), apagadas=list(range(0, I_ACU[0])) + list(range(I_MAN[0], N)))
    xa, xb, ya, yb = caja_rango(g, I_ACU[0], I_ACU[-1])
    t = Lienzo()
    y = t.titulo(["ACUMULACIÓN"], 150, tam=124, numero="C1/")
    t.parrafo("El precio se mueve **de lado** y junta órdenes arriba y abajo. "
              "Marcá el **máximo** y el **mínimo** del rango.", y + 34, tam=33)
    encabezado_grafico(t, 72, 500)
    t.pastilla((xa + xb) / 2, ya - 58, "RANGO", tam=20, ancla="centro")
    xr = g.x(N - 1) + g._paso * 0.5
    t.pastilla(xr, ya - 44, "MÁXIMO", tam=18, fondo=(255, 255, 255, 235), ancla="der")
    t.pastilla(xr, yb + 10, "MÍNIMO", tam=18, fondo=(255, 255, 255, 235), ancla="der")
    t.pie()
    return t.pegar(a_1080(g))


def slide_manipulacion():
    g = grafico(fondo_negro(5), apagadas=list(range(0, I_MAN[0])) + list(I_EXP))
    xa, xb, ya, yb = caja_rango(g, I_ACU[0], I_ACU[-1], color=(170, 175, 172))
    cx, cy = g.x(I_BARRIDA), (g._y(RANGO[0]) + g._y(DATOS[I_BARRIDA].l)) / 2 + 4
    circulo(g, cx, cy, 62)
    t = Lienzo()
    y = t.titulo(["MANIPULACIÓN"], 150, tam=118, numero="C2/")
    t.parrafo("Rompe el rango para un lado **y vuelve.** Es una trampa: saca a los que "
              "entraron apurados. **Esa no es la dirección real.**", y + 34, tam=33)
    encabezado_grafico(t, 72, 500)
    t.pastilla(cx + 74, cy - 18, "BARRIDA DEL MÍNIMO", tam=20, fondo=ROJO + (255,), color=(255, 255, 255))
    t.pie()
    return t.pegar(a_1080(g))


def slide_expansion():
    g = grafico(fondo_negro(6), apagadas=list(range(0, I_MAN[0])))
    caja_rango(g, I_ACU[0], I_ACU[-1], color=(170, 175, 172))
    xa, xb, ye, ys, yt = posicion(g, 21, I_TP)
    flecha(g, (g.x(21), g._y(ENTRADA) - 14), (g.x(I_TP) - 8, g._y(TP) + 22))
    t = Lienzo()
    y = t.titulo(["EXPANSIÓN"], 150, tam=124, numero="C3/")
    t.parrafo("Vuelve adentro del rango y sale **fuerte para el otro lado.** Ahí entro: "
              "stop debajo de la trampa y objetivo **2 a 1.**", y + 34, tam=33)
    encabezado_grafico(t, 72, 500)
    t.pastilla(xb, yt - 50, "TAKE PROFIT", tam=20, fondo=VERDE + (255,), color=(6, 30, 14), ancla="der")
    t.pastilla(xb, ye - 17, "ENTRADA", tam=18, fondo=(255, 255, 255, 235), ancla="der")
    t.pastilla(xb, ys + 10, "STOP LOSS", tam=18, fondo=ROJO + (255,), color=(255, 255, 255), ancla="der")
    t.pie()
    return t.pegar(a_1080(g))


def slide_corte():
    img = fondo_verde()
    t = Lienzo()
    f = t.f(F_TIT, 76)
    t.escribir(W / 2 - t.ancho("PERO…", f, -0.04 * 76 * S) / S / 2, 380, "PERO…", f, (8, 40, 18, 255),
               -0.04 * 76 * S)
    y = t.titulo(["SI NO HAY", "MANIPULACIÓN,", "NO HAY ENTRADA"], 500, tam=112)
    t.parrafo("Es mecánico: **sin las 3 confirmaciones no se opera.** "
              "Así sacás la emoción del trading.", y + 40, tam=33, color=(230, 255, 236))
    t.pie()
    return t.pegar(img)


def _play(img, cx, cy, r):
    """Botón de reproducir: círculo oscuro translúcido, aro blanco y triángulo blanco."""
    k = 4
    capa = Image.new("RGBA", (W * k, H * k), (0, 0, 0, 0))
    sm = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sm).ellipse([cx - r - 6, cy - r + 4, cx + r + 6, cy + r + 16], fill=(0, 0, 0, 120))
    img.alpha_composite(sm.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(capa)
    C, R = cx * k, cy * k
    rr = r * k
    d.ellipse([C - rr, R - rr, C + rr, R + rr], fill=(12, 16, 14, 190), outline=(255, 255, 255, 235), width=5 * k)
    tw = rr * 0.42
    d.polygon([(C - tw * 0.75, R - tw), (C + tw * 1.05, R), (C - tw * 0.75, R + tw)], fill=(255, 255, 255, 255))
    img.alpha_composite(capa.resize((W, H), Image.LANCZOS))


def slide_cta():
    """CTA: miniatura de la clase (ESTRATEGIA DE ORO) con botón de play + Comentá C3."""
    img = fondo_negro(8).convert("RGBA")
    t = Lienzo()
    yt = t.titulo(["¿QUERÉS LA CLASE CON", "LA ESTRATEGIA [COMPLETA]?"], 200, tam=100)
    # miniatura con marco, sombra y resplandor verde
    mw = 960
    ruta_mini = BASE / "originales/miniatura_oro.jpg"
    mini = Image.open(ruta_mini).convert("RGB")
    mh = round(mw * mini.height / mini.width)
    x0, y0 = (W - mw) // 2, round(yt + 60)
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).rounded_rectangle([x0 + 30, y0 + 30, x0 + mw - 30, y0 + mh - 30], radius=40, fill=150)
    capa = Image.new("RGBA", (W, H), (20, 200, 90, 0))
    capa.putalpha(glow.filter(ImageFilter.GaussianBlur(60)))
    img.alpha_composite(capa)
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rounded_rectangle([x0, y0 + 14, x0 + mw, y0 + mh + 14], radius=22, fill=(0, 0, 0, 170))
    img.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(16)))
    tj = _tarjeta(ruta_mini, mw, mh, radio=22)
    img.alpha_composite(tj, (x0, y0))
    # botón de play (neutro, tipo reproductor) centrado en la miniatura
    _play(img, x0 + mw // 2, y0 + mh // 2, 66)
    # comenta C3
    f = t.f(F_TIT, 76)
    pal = "COMENTÁ \u201cC3\u201d"
    w = t.ancho(pal, f, -0.03 * 76 * S) / S
    yb = y0 + mh + 62
    t.d.rounded_rectangle([(W / 2 - w / 2 - 40) * S, yb * S, (W / 2 + w / 2 + 40) * S, (yb + 120) * S],
                          radius=26 * S, fill=VERDE + (255,))
    t.escribir(W / 2 - w / 2, yb + 33, pal, f, (6, 30, 14, 255), -0.03 * 76 * S)
    t.parrafo("y te la paso **por privado.**", yb + 162, tam=33)
    t.pie(flecha=False)
    return t.pegar(img.convert("RGB"))


SLIDES = [slide_c3, slide_resultados, slide_15m, slide_acumulacion, slide_manipulacion,
          slide_expansion, slide_cta]


def main():
    out = BASE / "salida"
    out.mkdir(exist_ok=True)
    hechas = []
    for n, fn in enumerate(SLIDES, 2):
        im = fn()
        ruta = out / f"slide_{n:02d}.png"
        im.save(ruta, optimize=True)
        hechas.append(im)
        print("OK", ruta)
    portada = out / "portada_final.png"
    todas = ([Image.open(portada).convert("RGB")] if portada.exists() else []) + hechas
    tw, th = 360, 450
    cols = 4
    filas = math.ceil(len(todas) / cols)
    hoja = Image.new("RGB", (cols * tw + (cols - 1) * 12, filas * th + (filas - 1) * 12), "white")
    for i, im in enumerate(todas):
        hoja.paste(im.resize((tw, th), Image.LANCZOS), ((i % cols) * (tw + 12), (i // cols) * (th + 12)))
    hoja.save(out / "carrusel_completo.png", optimize=True)


if __name__ == "__main__":
    main()
