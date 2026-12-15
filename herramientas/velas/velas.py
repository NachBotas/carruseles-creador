"""Velas japonesas con estilo de grafico limpio (TradingView en blanco y negro).

Reglas que hacen que no queden truchas:
  * open de cada vela = close de la anterior (oro/forex no tiene gaps).
  * mechas de largo variable; algunas velas casi sin mecha.
  * cuerpos variables: impulsos largos, consolidacion chica, dojis.
  * maximos y minimos coherentes con lo que se quiere mostrar
    (barrida de liquidez, doble suelo, etc.).
  * bordes nitidos: se dibuja a 4x y se reduce.

Uso rapido:
    from velas import Grafico, generar
    g = Grafico(1080, 1350)
    datos = generar("barrida_maximo", n=12, semilla=3)
    g.velas(datos, caja=(80, 300, 1000, 900))
    g.guardar("prueba.png")
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

S = 4  # supersampling

# --- paleta medida sobre los carruseles de referencia -----------------
FONDO_CENTRO = (246, 246, 246)
FONDO_BORDE = (226, 226, 226)
PUNTO = (219, 219, 219)
TINTA = (24, 24, 24)          # borde y mecha
ALCISTA = (250, 250, 250)     # cuerpo alcista (blanco)
BAJISTA = (14, 14, 14)        # cuerpo bajista (negro)
VERDE_ZONA = (40, 170, 45)
ROJO_ZONA = (230, 40, 50)
ROJO_CIRCULO = (214, 40, 40)


# temas: "claro" = blanco y negro sobre gris (referencia @pedro.bogni)
#        "oscuro" = velas solidas sobre fondo negro (alcista verde, bajista blanca)
TEMAS = {
    "claro": {"borde": TINTA, "alcista": ALCISTA, "bajista": BAJISTA, "solida": False,
              "apagada": (205, 205, 205)},
    "oscuro": {"borde": None, "alcista": (34, 200, 98), "bajista": (242, 54, 69),
               "solida": True, "apagada": (58, 63, 60)},
    "oscuro_bn": {"borde": None, "alcista": (34, 214, 100), "bajista": (236, 236, 236),
                  "solida": True, "apagada": (62, 68, 64)},
}


@dataclass
class Vela:
    o: float
    h: float
    l: float
    c: float


# ----------------------------------------------------------------------
# Generacion de datos
# ----------------------------------------------------------------------
def _vela(rng, o, c, vol):
    """Arma una vela con mechas realistas a partir de open y close."""
    cuerpo = abs(c - o)
    # mechas: la mayoria cortas, a veces largas (rechazo)
    def mecha():
        r = rng.random()
        if r < 0.18:
            return rng.uniform(0, 0.08) * vol
        if r < 0.85:
            return rng.uniform(0.15, 0.6) * vol
        return rng.uniform(0.7, 1.4) * vol
    h = max(o, c) + mecha()
    l = min(o, c) - mecha()
    if cuerpo < 0.08 * vol:  # doji: mechas a los dos lados
        h += 0.2 * vol
        l -= 0.2 * vol
    return Vela(o, h, l, c)


def desde_closes(closes, vol=1.0, semilla=0, inicio=None):
    """Convierte una lista de cierres en velas coherentes."""
    rng = random.Random(semilla)
    if inicio is None:
        paso0 = (closes[1] - closes[0]) if len(closes) > 1 else vol
        o = closes[0] - paso0 * rng.uniform(0.5, 1.0)
    else:
        o = inicio
    out = []
    for c in closes:
        out.append(_vela(rng, o, c, vol))
        o = c
    return out


def camino(puntos, n, vol=1.0, semilla=0, ruido=0.55):
    """Cierres que pasan por los puntos clave [(indice, precio), ...]
    con retrocesos naturales en el medio."""
    rng = random.Random(semilla)
    closes = []
    for i in range(n):
        # interpolacion lineal entre puntos clave
        for (i0, p0), (i1, p1) in zip(puntos, puntos[1:]):
            if i0 <= i <= i1:
                t = (i - i0) / max(1, i1 - i0)
                base = p0 + (p1 - p0) * t
                break
        else:
            base = puntos[-1][1]
        es_clave = any(i == k for k, _ in puntos)
        closes.append(base if es_clave else base + rng.gauss(0, ruido) * vol)
    return closes


def generar(patron, n=14, semilla=1, vol=1.0):
    """Patrones listos: alcista, bajista, doble_suelo, barrida_maximo,
    barrida_minimo, rango."""
    p = {
        "alcista": [(0, 0), (n // 3, 4), (n // 2, 3), (n - 1, 9)],
        "bajista": [(0, 9), (n // 3, 5), (n // 2, 6), (n - 1, 0)],
        "doble_suelo": [(0, 9), (n // 3, 1), (n // 2, 3.5), (2 * n // 3, 0.9), (n - 1, 8)],
        "barrida_maximo": [(0, 0), (n // 3, 7), (n // 2, 3), (n - 2, 7.6), (n - 1, 5)],
        "barrida_minimo": [(0, 9), (n // 3, 2), (n // 2, 6), (n - 2, 1.4), (n - 1, 4)],
        "rango": [(0, 4), (n // 4, 6), (n // 2, 3), (3 * n // 4, 6), (n - 1, 4)],
    }[patron]
    return desde_closes(camino(p, n, vol, semilla), vol, semilla)


# ----------------------------------------------------------------------
# Dibujo
# ----------------------------------------------------------------------
class Grafico:
    def __init__(self, w=1080, h=1350, fondo=True, tema="claro"):
        self.w, self.h = w, h
        self.tema = TEMAS[tema]
        self.img = Image.new("RGB", (w * S, h * S), FONDO_CENTRO)
        self.d = ImageDraw.Draw(self.img)
        if fondo is True:
            self._fondo()
        elif isinstance(fondo, Image.Image):   # fondo propio (ej. negro texturado)
            self.img = fondo.convert("RGB").resize((w * S, h * S), Image.LANCZOS)
            self.d = ImageDraw.Draw(self.img)
        self._escala = None

    # fondo gris con vineta suave y grilla de puntos
    def _fondo(self):
        w, h = self.w, self.h
        g = Image.new("L", (w // 8, h // 8))
        cx, cy = g.width / 2, g.height * 0.45
        rmax = math.hypot(cx, cy)
        g.putdata([int(255 * min(1, math.hypot(x - cx, y - cy) / rmax) ** 1.6)
                   for y in range(g.height) for x in range(g.width)])
        g = g.resize((w * S, h * S), Image.BILINEAR)
        borde = Image.new("RGB", g.size, FONDO_BORDE)
        self.img = Image.composite(borde, self.img, g)
        self.d = ImageDraw.Draw(self.img)
        paso, r = 66, 4.2
        ox = (w - paso * (w // paso)) / 2 + paso / 2 - paso / 2
        for y in range(paso // 2, h, paso):
            for x in range(int(ox) + paso // 2, w, paso):
                self.d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=PUNTO)

    def _y(self, precio):
        lo, hi, y0, y1 = self._escala
        return y1 - (precio - lo) / (hi - lo) * (y1 - y0)

    def velas(self, datos, caja, ancho=None, paso=None, borde=1.5,
              colores=None, rango=None, apagadas=()):
        """Dibuja velas dentro de caja=(x0, y0, x1, y1).
        colores: dict indice -> (relleno) para pintar velas puntuales.
        apagadas: indices que se dibujan en gris (para resaltar el resto)."""
        x0, y0, x1, y1 = caja
        n = len(datos)
        paso = paso or (x1 - x0) / n
        ancho = ancho or paso * 0.78
        lo = min(v.l for v in datos) if rango is None else rango[0]
        hi = max(v.h for v in datos) if rango is None else rango[1]
        self._escala = (lo, hi, y0, y1)
        self._x0, self._paso = x0, paso
        bw = borde * S
        tm = self.tema
        for i, v in enumerate(datos):
            cx = x0 + paso * (i + 0.5)
            relleno = tm["alcista"] if v.c >= v.o else tm["bajista"]
            if colores and i in colores:
                relleno = colores[i]
            if i in apagadas:
                relleno = tm["apagada"]
            tinta = relleno if tm["solida"] or i in apagadas and tm["solida"] else tm["borde"]
            if i in apagadas and not tm["solida"]:
                tinta = (175, 175, 175)
            # mecha
            self.d.rectangle([(cx * S - bw / 2), self._y(v.h) * S,
                              (cx * S + bw / 2), self._y(v.l) * S], fill=tinta)
            top, bot = self._y(max(v.o, v.c)), self._y(min(v.o, v.c))
            if bot - top < 3:  # cuerpo minimo visible
                m = (top + bot) / 2
                top, bot = m - 1.5, m + 1.5
            self.d.rectangle([(cx - ancho / 2) * S, top * S, (cx + ancho / 2) * S, bot * S],
                             fill=tinta)
            if not tm["solida"] and (bot - top) * S > 2 * bw:
                self.d.rectangle([(cx - ancho / 2) * S + bw, top * S + bw,
                                  (cx + ancho / 2) * S - bw, bot * S - bw], fill=relleno)
        return self

    def x(self, i):
        return self._x0 + self._paso * (i + 0.5)

    # --- anotaciones -------------------------------------------------
    def linea(self, precio, xa, xb, grosor=3, color=TINTA):
        y = self._y(precio)
        self.d.rectangle([xa * S, (y - grosor / 2) * S, xb * S, (y + grosor / 2) * S], fill=color)

    def linea_y(self, y, xa, xb, grosor=3, color=TINTA):
        self.d.rectangle([xa * S, (y - grosor / 2) * S, xb * S, (y + grosor / 2) * S], fill=color)

    def vertical(self, x, ya, yb, grosor=4, color=TINTA):
        self.d.rectangle([(x - grosor / 2) * S, ya * S, (x + grosor / 2) * S, yb * S], fill=color)

    def circulo(self, cx, cy, r, grosor=4, color=ROJO_CIRCULO):
        self.d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S],
                       outline=color, width=int(grosor * S))

    def posicion(self, xa, xb, entrada, objetivo, stop, alfa=0.32, alfa_stop=0.38):
        """Herramienta 'posicion larga/corta' de TradingView: zona verde
        (objetivo) y roja (stop) semitransparentes por encima de las velas."""
        capa = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        dc = ImageDraw.Draw(capa)
        ye, yo, ys = self._y(entrada), self._y(objetivo), self._y(stop)
        a = int(255 * alfa)
        dc.rectangle([xa * S, min(ye, yo) * S, xb * S, max(ye, yo) * S], fill=VERDE_ZONA + (a,))
        dc.rectangle([xa * S, min(ye, ys) * S, xb * S, max(ye, ys) * S], fill=ROJO_ZONA + (int(255 * alfa_stop),))
        self.img = Image.alpha_composite(self.img.convert("RGBA"), capa).convert("RGB")
        self.d = ImageDraw.Draw(self.img)

    def punteada(self, a, b, grosor=1.1, guion=6, hueco=5, color=(95, 95, 95)):
        (xa, ya), (xb, yb) = a, b
        largo = math.hypot(xb - xa, yb - ya)
        ux, uy = (xb - xa) / largo, (yb - ya) / largo
        t = 0.0
        while t < largo:
            e = min(t + guion, largo)
            self.d.line([(xa + ux * t) * S, (ya + uy * t) * S,
                         (xa + ux * e) * S, (ya + uy * e) * S], fill=color, width=int(grosor * S))
            t += guion + hueco

    def guardar(self, ruta):
        self.img.resize((self.w, self.h), Image.LANCZOS).save(ruta, optimize=True)
        return ruta


def smt(tipo="maximo", n=11, semilla=1, vol=1.0):
    """Dos activos correlacionados (ej. XAU/USD y XAU/EUR) con divergencia:
    en el A el ultimo tramo BARRE el maximo/minimo previo, en el B NO.
    Devuelve (velas_a, velas_b, nivel_a, nivel_b, i_extremo)."""
    rng = random.Random(semilla)
    if tipo == "maximo":
        pts = [(0, 0), (n // 2 - 1, 7), (n // 2 + 2, 2.6), (n - 2, 6.6)]
    else:
        pts = [(0, 9), (n // 2 - 1, 2), (n // 2 + 2, 6.4), (n - 2, 2.4)]
    base = camino(pts, n - 1, vol, semilla, ruido=0.45)
    # ultima vela: rechazo en contra del barrido
    base.append(base[-1] + (-2.2 if tipo == "maximo" else 2.2) * vol)

    def serie(sem, barre):
        cl = [c + random.Random(sem + i).gauss(0, 0.18) * vol for i, c in enumerate(base)]
        v = desde_closes(cl, vol, sem)
        i0 = n // 2 - 1
        if tipo == "maximo":
            nivel = max(x.h for x in v[: i0 + 2])
            for k in (n - 2, n - 1):
                v[k].h = min(v[k].h, nivel - 0.15 * vol)
                v[k].h = max(v[k].h, max(v[k].o, v[k].c) + 0.05 * vol)
            if barre:
                v[n - 1].h = nivel + rng.uniform(0.35, 0.7) * vol
                v[n - 1].o = v[n - 2].c = max(v[n - 2].c, nivel - 0.2 * vol)
                v[n - 2].h = max(v[n - 2].h, v[n - 2].c + 0.1 * vol)
        else:
            nivel = min(x.l for x in v[: i0 + 2])
            for k in (n - 2, n - 1):
                v[k].l = max(v[k].l, nivel + 0.15 * vol)
                v[k].l = min(v[k].l, min(v[k].o, v[k].c) - 0.05 * vol)
            if barre:
                v[n - 1].l = nivel - rng.uniform(0.35, 0.7) * vol
                v[n - 1].o = v[n - 2].c = min(v[n - 2].c, nivel + 0.2 * vol)
                v[n - 2].l = min(v[n - 2].l, v[n - 2].c - 0.1 * vol)
        return v, nivel

    a, na = serie(semilla * 31 + 7, True)
    b, nb = serie(semilla * 31 + 8, False)
    return a, b, na, nb, n - 1


def puente(anclas, ticks=24, sigma=0.5, semilla=1, n=None):
    """Velas REALISTAS: simula el precio tick a tick (puente browniano entre
    puntos ancla) y arma cada vela con open/high/low/close de sus ticks.
    Las mechas y los cuerpos salen solos, como en un grafico real.

    anclas: [(t, precio)] o [(t, precio, sigma)], con t en unidades de vela
            (t=10.5 = mitad de la vela 10). Sirve para forzar el patron
            (ej. el minimo de la barrida a mitad de una vela).
    sigma:  volatilidad por vela (se puede pisar por tramo con el 3er valor).
    """
    rng = np.random.default_rng(semilla)
    n = n or int(math.ceil(anclas[-1][0]))
    total = n * ticks
    path = np.empty(total + 1)
    pts = [(int(round(a[0] * ticks)), a[1], a[2] if len(a) > 2 else sigma) for a in anclas]
    if pts[0][0] > 0:
        pts.insert(0, (0, pts[0][1], pts[0][2]))
    if pts[-1][0] < total:
        pts.append((total, pts[-1][1], pts[-1][2]))
    for (i0, p0, _), (i1, p1, sg) in zip(pts, pts[1:]):
        k = i1 - i0
        if k <= 0:
            continue
        inc = rng.normal(0, sg / math.sqrt(ticks), k)
        # colas pesadas: algun tick con salto (mechas largas ocasionales)
        saltos = rng.random(k) < 0.015
        inc[saltos] *= rng.uniform(2.5, 4.0, saltos.sum())
        w = np.concatenate([[0], np.cumsum(inc)])
        lin = np.linspace(0, 1, k + 1)
        w = w - lin * w[-1]                      # puente: arranca y termina en 0
        path[i0:i1 + 1] = p0 + (p1 - p0) * lin + w
    out = []
    for j in range(n):
        seg = path[j * ticks:(j + 1) * ticks + 1]
        v = Vela(float(seg[0]), float(seg.max()), float(seg.min()), float(seg[-1]))
        # en el mercado real casi nunca se cierra justo en el maximo/minimo:
        # si una punta quedo sin mecha, casi siempre lleva una chiquita
        r = max(v.h - v.l, 1e-6)
        if v.h - max(v.o, v.c) < 0.05 * r and rng.random() < 0.8:
            v.h += r * rng.uniform(0.06, 0.28)
        if min(v.o, v.c) - v.l < 0.05 * r and rng.random() < 0.8:
            v.l -= r * rng.uniform(0.06, 0.28)
        out.append(v)
    return out
