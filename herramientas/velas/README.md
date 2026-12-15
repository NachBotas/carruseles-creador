# Velas realistas

Gráficos de velas en el estilo de @pedro.bogni (referencia en
`referencias/pedro-bogni-smt-oro/`): blanco y negro, limpio, como un TradingView
sin ejes, sobre fondo gris claro con grilla de puntos.

![réplica](pruebas/replica_oro.png)

## Qué hace que no queden truchas
1. **Continuidad:** el open de cada vela es el close de la anterior. El oro y el forex
   no tienen huecos entre velas; si los hay, se nota que está dibujado a mano.
2. **Mechas variables:** ~18 % casi sin mecha, ~67 % mechas cortas, ~15 % mechas largas
   (rechazos). Nunca todas iguales.
3. **Cuerpos variables:** impulsos largos, consolidación con cuerpos chicos, algún doji
   (cuerpo mínimo con mecha a los dos lados).
4. **Estructura con lógica:** los movimientos van en ondas (impulso, retroceso, impulso).
   El patrón que se explica (barrida, doble suelo) tiene que verse claro; el resto, ruido suave.
5. **Correlación (SMT):** los dos activos tienen casi la misma forma; solo cambia
   el último tramo (uno barre el nivel, el otro no).
6. **Bordes nítidos:** se dibuja a 4× y se reduce.

## Medidas (sobre lienzo de 1080 de ancho)
| Elemento | Valor |
|---|---|
| Paso entre velas | 31–38 px |
| Ancho del cuerpo | 24 px (≈ 78 % del paso) |
| Borde y mecha | 1,5 px, `#181818` |
| Vela alcista | relleno `#FAFAFA` (blanco) con borde |
| Vela bajista | relleno `#0E0E0E` (negro) |
| Fondo | gris `#F6F6F6` al centro → `#E2E2E2` en los bordes |
| Puntos de la grilla | Ø 8 px, `#DBDBDB`, cada 66 px |
| Nivel (máximo/mínimo) | línea negra de 3 px |
| Círculo de "manipulación" | rojo `#D62828`, 4 px, Ø ≈ 115 px |
| Zona de objetivo | verde `#28AA2D` al 32 % (las velas negras quedan verde oscuro) |
| Zona de stop | rojo `#E62832` al 38 % |
| Línea entrada → objetivo | punteada gris de 1 px |
| Etiquetas de par (XAU/USD) | serif bold itálica, a veces sobre bloque amarillo |

## Velas más realistas: `puente()` (recomendado)
Simula el precio **tick a tick** (puente browniano entre puntos ancla) y arma cada vela con el
open/high/low/close de sus ticks. Así las mechas y los cuerpos salen solos, como en un gráfico real.
- Los **giros** (máximos y mínimos de cada onda) se ponen a **mitad de vela** (t = 12.4, no 12.0):
  en el mercado real el giro pasa dentro de la vela y deja mecha.
- Volatilidad dentro de la vela alta (`sigma` ≈ 0.9–1.3 por vela): si es baja, todas las velas
  cierran en su máximo o mínimo y se nota falso.
- Si una vela queda sin mecha de un lado, el 80 % de las veces se le agrega una chiquita.
- Velas finas y muchas (35–45 en el ancho del slide), como un 15m real.
- Tema `oscuro`: alcista verde `#22C862`, bajista roja `#F23645` (colores de TradingView).
```python
v = puente([(0, 7.4), (5.55, 1.3), (7.3, 3.8, 0.9), ...], ticks=40, semilla=6)
```
Ejemplo completo con acumulación → manipulación → expansión: `carruseles/oro-tradingview-claude/slides.py`.

## Uso
```python
import sys; sys.path.insert(0, "herramientas/velas")
from velas import Grafico, generar, smt, desde_closes, Vela

g = Grafico(1080, 1350)                         # fondo con puntos incluido
v = generar("doble_suelo", n=16, semilla=3)     # alcista, bajista, doble_suelo,
                                                # barrida_maximo, barrida_minimo, rango
g.velas(v, caja=(80, 300, 1000, 1000))
g.linea(max(x.h for x in v[:5]), 100, 1000)     # nivel por precio
g.circulo(g.x(14), 420, 58)                     # g.x(i) = centro de la vela i
g.posicion(g.x(9), g.x(15), entrada=..., objetivo=..., stop=...)
g.guardar("grafico.png")

a, b, nivel_a, nivel_b, i = smt("maximo", n=11, semilla=4)   # par con divergencia
```
- Para velas puntuales: `desde_closes([...cierres...])` o una lista de `Vela(o, h, l, c)`.
- `colores={índice: (r, g, b)}` en `g.velas` pinta velas específicas.
- Si la semilla no queda linda, probar otra: cambia el ruido, no el patrón.

## Tema oscuro
`Grafico(1080, 1350, fondo=<imagen>, tema="oscuro")`: velas sólidas, alcista verde `#22D664`,
bajista blanca `#ECECEC`. `apagadas=[índices]` las pinta en gris para resaltar una parte del gráfico.
Ejemplo completo: `carruseles/oro-tradingview-claude/slides.py`.

## Pruebas
- `pruebas/replica_oro.py` → réplica del gráfico de la portada de referencia (calibración).
- `pruebas/demo.py` → slide SMT generada sola + muestrario de los 6 patrones.
