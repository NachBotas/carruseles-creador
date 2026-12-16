# ¿Cómo saber la dirección del oro con TradingView y Claude?

Portada con foto (generada aparte). Cambios hechos con `editar_portada.py`:
- "¿CÓMO USAR" → "¿CÓMO SABER", en la misma fuente del original (**Raleway Bold**, 73 px, tracking −1,9).
- "y Claude" rediseñado. Variantes: `pastilla` (naranja degradado + neón, letras blancas),
  `logo` (estrella naranja + "Claude" blanco, como el lockup de TradingView), `neon` (vidrio oscuro con borde naranja). **Elegida: neon** → `salida/portada_final.png`.

```
python3 carruseles/oro-tradingview-claude/editar_portada.py todas
```
Salida 1080×1350 en `salida/` + `comparacion.png`.

Truco reutilizable: `rellenar()` borra textos de una foto rellenando con el fondo oscuro de alrededor
(no toma la caja blanca ni otros textos, así no deja halo).

## Carrusel "Sistema C3" (`slides.py`)
Estilo @janbasx en verde: negro texturado con resplandor verde abajo, títulos Inter Display Black
apretados, número de paso en verde itálica ("1/", "C1/"), slide de corte en verde, CTA "Comentá C3".
Cuenta: **@alanmiqueas.tt** con tilde azul de verificado en el pie de cada slide.
Velas con `herramientas/velas` (tema `oscuro`: alcista verde, bajista blanca, grilla y escala de precios como TradingView).

| # | Slide |
|---|---|
| 1 | Portada (`portada_final.png`) |
| 2 | Solo aplico el sistema C3: 3 confirmaciones numeradas + take profit +2R |
| 3 | "Antes de mostrarte la estrategia, quiero que veas mis resultados": collage de 7 retiros con los montos visibles, con el símbolo $, la D de USD y SDT de USDT tapados con cartel rojo (`SIN_DOLAR` en slides.py tapa el $ con un cartel rojo) |
| 4 | 1/ Solo velas de 15 minutos (apertura NY, también Asia) |
| 5 | C1/ Acumulación: rango con máximo y mínimo |
| 6 | C2/ Manipulación: barrida del mínimo (trampa) |
| 7 | C3/ Expansión: entrada, stop debajo de la trampa, TP 2 a 1 |
| 8 | CTA: "¿Querés la clase con la estrategia completa?" + miniatura editada "ESTRATEGIA DE ORO" (`editar_miniatura.py` → `originales/miniatura_oro.jpg`) con botón de play + Comentá "C3" y te la paso por privado. Sin mencionar YouTube (mantiene el FOMO). |

(El slide de corte "Pero… si no hay manipulación" se sacó; la función `slide_corte` queda por si se quiere usar.)

`python3 carruseles/oro-tradingview-claude/slides.py` → `salida/slide_02..08.png` + `carrusel_completo.png`.
Los datos de la sesión están en `sesion()`: editar ahí para cambiar el gráfico.
