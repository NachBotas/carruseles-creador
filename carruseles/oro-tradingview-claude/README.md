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
