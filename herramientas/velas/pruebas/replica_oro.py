"""Replica del grafico de la portada de referencia (ORO) para calibrar el estilo."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from velas import Grafico, Vela, BAJISTA

# (high, open, close, low) medidos en pixeles sobre la referencia (y crece hacia abajo)
px = [(183,228,375,388),(363,372,431,461),(412,429,615,632),(612,618,639,640),
      (640,642,725,730),(690,718,758,768),(645,713,653,743),(607,655,615,660),
      (588,615,665,697),(658,663,737,742),(728,737,753,765),(602,737,626,745),
      (330,617,380,640),(352,380,450,472),(445,453,462,476),(389,462,403,492),
      (236,403,250,417),(236,254,300,315),(160,300,240,330),(108,242,120,253)]
# open = close anterior para que no haya huecos
datos, prev = [], None
for h, o, c, l in px:
    o = prev if prev is not None else o
    datos.append(Vela(-o, -h, -l, -c)); prev = c

DY = 380 - 60          # la referencia mide 1440 de alto; subo el grafico
g = Grafico(1080, 1350)
x0, paso = 100 + 146 - 15.5, 31
g.velas(datos, (x0, 0 + DY, x0 + paso * len(datos), 1000 + DY), ancho=24, paso=paso,
        rango=(-1000, 0), colores={13: BAJISTA, 17: BAJISTA})
g.posicion(100 + 487, 100 + 735, entrada=-620, objetivo=-183, stop=-790)
g.linea(-181, 133, 946, grosor=3)
g.punteada((g.x(11), 600 + DY), (g.x(19), 183 + DY))
g.guardar(pathlib.Path(__file__).with_name("replica_oro.png"))
