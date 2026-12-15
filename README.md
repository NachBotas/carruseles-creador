# Carruseles creador

Recursos para armar carruseles de Instagram (@nicolasgonzalez.es y @alanmiqueas.tt, verificado).

```
referencias/      carruseles de otros, desglosados (estilo, estructura, por qué funcionan)
herramientas/     scripts reutilizables
carruseles/       carruseles terminados, cada uno con sus originales y su salida
```

## Herramientas
| Carpeta | Para qué | Uso |
|---|---|---|
| `herramientas/unificar/` | Deja todas las slides de un carrusel parejas: 1080×1350, encabezado con foto y @usuario, pastilla "PASO N", títulos en Inter, puntitos y flecha. | `python3 herramientas/unificar/unificar.py carruseles/<nombre>/slides.json` |
| `herramientas/velas/` | Gráficos de velas realistas (estilo TradingView en blanco y negro): patrones, SMT, zonas de compra/venta, niveles y círculos. | ver `herramientas/velas/README.md` |
| `herramientas/instagram/` | Baja todas las slides y el texto de un carrusel público de Instagram, sin login. | `python3 herramientas/instagram/descargar.py <link> <carpeta>` |

## Referencias
| Carpeta | Qué es |
|---|---|
| `referencias/ramiro-cubria/` | Estilo "noticia tech": fondo oscuro, acento de color, mockups, CTA "COMENTÁ PALABRA". |
| `referencias/janbasx-carruseles-claude/` | Tutorial en pasos "1/ 2/ 3/", rojo/negro, persona recortada delante del título. |
| `referencias/pedro-bogni-smt-oro/` | Educativo de trading: fondo claro con puntitos, velas, CTA "Comentá ORO" (972 comentarios). |

## Carruseles
| Carpeta | Estado |
|---|---|
| `carruseles/mercadolibre-claude/` | Terminado y cargado en Canva (diseño DAHd1mutfLs). |
| `carruseles/oro-tradingview-claude/` | Portada: título corregido y 3 variantes de "y Claude". |

## Herramientas del entorno
- Imágenes: Python + Pillow + numpy (+ `pip install opencv-python-headless` para rellenar fondos).
- Fuentes: Inter en `/usr/share/fonts/opentype/inter/`; Raleway y Montserrat en `fuentes/` (bajadas de Google Fonts).
- Generar imágenes: Canva MCP (`generate-image`) ya conectado; OpenAI necesita API key.
- Links de YouTube/TikTok/Pinterest: `pip install yt-dlp gallery-dl` (no quedan instalados entre sesiones).
- Canva conectado por MCP: subir con `create-upload-url` y poner cada slide como fondo de página.
