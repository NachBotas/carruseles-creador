"""Prueba del generador: slide SMT (como la de referencia) + muestrario de patrones."""
import sys, pathlib
aqui = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(aqui.parent))
from velas import Grafico, generar, smt

# Slide estilo "Si uno manipula un maximo y el otro no"
g = Grafico(1080, 1350)
for fila, tipo in enumerate(["maximo", "minimo"]):
    a, b, na, nb, ie = smt(tipo, n=11, semilla=4 + fila)
    y0 = 200 + fila * 560
    for col, (v, nivel, barre) in enumerate([(b, nb, False), (a, na, True)]):
        x0 = 60 + col * 540
        lo = min(min(x.l for x in a), min(x.l for x in b))
        hi = max(max(x.h for x in a), max(x.h for x in b))
        g.velas(v, (x0, y0, x0 + 420, y0 + 380), rango=(lo - 0.3, hi + 0.3), ancho=24, paso=38)
        x_ext = g.x(ie)
        xa = g.x(3) - 10
        g.linea(nivel, xa, x_ext + 50)
        y = g._y(nivel)
        g.circulo(x_ext - 18, y, 58)
g.guardar(aqui / "demo_smt.png")

# Muestrario de patrones
g = Grafico(1080, 1350)
pat = ["alcista", "bajista", "doble_suelo", "barrida_maximo", "barrida_minimo", "rango"]
for k, p in enumerate(pat):
    x0, y0 = 50 + (k % 2) * 520, 60 + (k // 2) * 430
    g.velas(generar(p, n=14, semilla=k + 2), (x0, y0, x0 + 470, y0 + 360), ancho=24)
g.guardar(aqui / "demo_patrones.png")
print("ok")
