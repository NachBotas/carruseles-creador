# Cómo automatizar Mercado Libre con Claude

7 slides: portada, pasos 1 a 5 y CTA "Comentá CLAUDE". Cargado en Canva (diseño `DAHd1mutfLs`).

- `originales/` — slides tal como las pasó Nico + `perfil.png`.
- `slides.json` — textos, etiquetas "Paso N" y recorte del contenido de cada slide.
- `editar_portada.py` — retoque de la portada: "Claude" en pastilla naranja con neón y flecha desde "Libre".
  `python3 editar_portada.py blanco` (estilos: plano, negro, blanco, brillo, oscuro). Elegido: **blanco**.
- `variantes/` — las 5 variantes de la pastilla y la comparación.
- `salida/` — PNG finales 1080×1350 + zip.

Regenerar:
```
python3 carruseles/mercadolibre-claude/editar_portada.py blanco
python3 herramientas/unificar/unificar.py carruseles/mercadolibre-claude/slides.json
```
