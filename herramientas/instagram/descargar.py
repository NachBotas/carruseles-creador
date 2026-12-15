"""Baja todas las slides de un carrusel publico de Instagram, sin login.

Uso:
    python3 herramientas/instagram/descargar.py <link> [carpeta_destino]

Acepta links /p/ID, /reel/ID y los /share/XXXX que da la app.
Usa la version "embed" publica del post (la misma que se usa para
insertar un post en una web). Ademas guarda el texto del post en texto.txt.
"""
import html
import re
import sys
import urllib.request
from pathlib import Path

UA = {"User-Agent": "Mozilla/5.0"}


def _get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.geturl(), r.read()


def codigo(link):
    m = re.search(r"/(?:p|reel|tv)/([A-Za-z0-9_-]+)", link)
    if m:
        return m.group(1)
    final, _ = _get(link)  # los /share/ redirigen al /p/ID
    m = re.search(r"/(?:p|reel|tv)/([A-Za-z0-9_-]+)", final)
    if not m:
        sys.exit(f"No pude sacar el ID del post de {link}")
    return m.group(1)


def _limpiar(u):
    for a, b in [("\\\\\\/", "/"), ("\\/", "/"), ("\\\\u0025", "%"), ("\\u0025", "%"),
                 ("\\\\u0026", "&"), ("\\u0026", "&")]:
        u = u.replace(a, b)
    return u


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    cod = codigo(sys.argv[1])
    destino = Path(sys.argv[2] if len(sys.argv) > 2 else cod)
    destino.mkdir(parents=True, exist_ok=True)
    _, raw = _get(f"https://www.instagram.com/p/{cod}/embed/captioned/")
    t = raw.decode("utf-8", "ignore")

    i = t.find("edge_sidecar_to_children")
    urls = []
    if i >= 0:  # carrusel
        for m in re.finditer(r'display_url\\":\\"(.*?)\\"', t[i:]):
            u = _limpiar(m.group(1))
            if u not in urls:
                urls.append(u)
    if not urls:  # post de una sola imagen: la de la portada
        m = re.search(r'class="EmbeddedMediaImage"[^>]*src="([^"]+)"', t)
        if m:
            urls.append(html.unescape(m.group(1)))
    if not urls:
        sys.exit("No encontre imagenes (puede ser un reel/video o un post privado).")

    for n, u in enumerate(urls, 1):
        _, data = _get(u)
        ext = "webp" if data[:4] == b"RIFF" else "jpg"
        (destino / f"{n:02d}.{ext}").write_bytes(data)
    cap = re.search(r'<div class="Caption">(.*?)(?:<div class="CaptionComments">|</div>)', t, re.S)
    if cap:
        txt = re.sub(r"<br\s*/?>", "\n", cap.group(1))
        txt = html.unescape(re.sub(r"<[^>]+>", "", txt)).strip()
        (destino / "texto.txt").write_text(txt + "\n")
    print(f"{len(urls)} slides en {destino}/")


if __name__ == "__main__":
    main()
