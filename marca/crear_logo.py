"""Foto de perfil de «Neon y Gasolina»: las iniciales «NG» en neón (rosa y cian) sobre fondo oscuro.

Estilo de neón de los 80, con el ambiente de Vice City pero sin copiar ningún logo de Rockstar.

Crea en esta carpeta:
  - perfil_1080.png          : foto de perfil para TikTok / Instagram (1080x1080)
  - perfil_youtube_800.png   : versión para YouTube (800x800, con margen para el recorte en círculo)
  - vista_previa*.png        : cómo se ven recortadas en círculo, en grande y en pequeño

Uso (desde la carpeta principal):  .venv\\Scripts\\python.exe marca\\crear_logo.py
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

CARPETA = Path(__file__).resolve().parent
TAM = 1080
ROSA = (255, 46, 136)
CIAN = (25, 227, 255)
BLANCO_ROSA = (255, 214, 235)
BLANCO_CIAN = (215, 250, 255)
FONDO_CENTRO = (44, 16, 70)
FONDO_BORDE = (8, 4, 18)


def fuente(tamano: int) -> ImageFont.FreeTypeFont:
    for nombre in ("ariblk.ttf", "arialbd.ttf"):
        try:
            return ImageFont.truetype(nombre, tamano)
        except OSError:
            continue
    return ImageFont.load_default()


def fondo(ancho: int = TAM, alto: int = TAM) -> Image.Image:
    """Degradado radial morado oscuro (más claro en el centro)."""
    peq = (max(2, ancho // 8), max(2, alto // 8))
    img = Image.new("RGB", peq)
    pix = img.load()
    cx, cy = peq[0] / 2, peq[1] / 2
    for y in range(peq[1]):
        for x in range(peq[0]):
            t = min(1.0, math.hypot((x - cx) / max(1.0, peq[0] / peq[1]), y - cy) / (peq[1] * 0.7))
            pix[x, y] = tuple(round(a + (b - a) * t) for a, b in zip(FONDO_CENTRO, FONDO_BORDE))
    return img.resize((ancho, alto), Image.BICUBIC)


def neon(lienzo: Image.Image, dibujar, color, nucleo) -> Image.Image:
    """Efecto de tubo de neón: halo ancho, halo cercano y el tubo con el centro casi blanco."""
    resultado = lienzo.convert("RGBA")
    for radio, alfa in ((48, 150), (18, 200), (6, 255)):
        capa = Image.new("RGBA", lienzo.size, (0, 0, 0, 0))
        dibujar(ImageDraw.Draw(capa), color + (alfa,))
        resultado = Image.alpha_composite(resultado, capa.filter(ImageFilter.GaussianBlur(radio)))
    capa = Image.new("RGBA", lienzo.size, (0, 0, 0, 0))
    dibujar(ImageDraw.Draw(capa), color + (255,))
    resultado = Image.alpha_composite(resultado, capa)
    capa = Image.new("RGBA", lienzo.size, (0, 0, 0, 0))
    dibujar(ImageDraw.Draw(capa), nucleo + (255,), fino=True)
    return Image.alpha_composite(resultado, capa.filter(ImageFilter.GaussianBlur(2)))


def crear() -> Image.Image:
    img = fondo()
    f = fuente(470)
    d = ImageDraw.Draw(img)
    ancho_n, ancho_g = d.textlength("N", font=f), d.textlength("G", font=f)
    separacion = -20
    x0 = (TAM - (ancho_n + ancho_g + separacion)) / 2
    caja = d.textbbox((0, 0), "N", font=f)
    y0 = (TAM - (caja[3] - caja[1])) / 2 - caja[1] - 10

    def letra(texto, x):
        def dibujar(dd, color, fino=False):
            if fino:  # el centro brillante del tubo: el contorno, más estrecho
                dd.text((x, y0), texto, font=f, fill=(0, 0, 0, 0), stroke_width=4, stroke_fill=color)
            else:
                dd.text((x, y0), texto, font=f, fill=(0, 0, 0, 0), stroke_width=16, stroke_fill=color)
        return dibujar

    img = neon(img, letra("N", x0), ROSA, BLANCO_ROSA)
    img = neon(img, letra("G", x0 + ancho_n + separacion), CIAN, BLANCO_CIAN)

    # Anillo de neón alrededor (rosa arriba, cian abajo), dentro del recorte en círculo
    def arco(inicio, fin):
        def dibujar(dd, color, fino=False):
            r = 470
            dd.arc((TAM / 2 - r, TAM / 2 - r, TAM / 2 + r, TAM / 2 + r), inicio, fin, fill=color, width=4 if fino else 12)
        return dibujar

    img = neon(img, arco(195, 345), ROSA, BLANCO_ROSA)
    img = neon(img, arco(15, 165), CIAN, BLANCO_CIAN)
    return img.convert("RGB")


def crear_youtube(tam: int = 800, escala: float = 0.86) -> Image.Image:
    """Versión para YouTube: algo más pequeña y centrada, para que el recorte en círculo no corte el anillo."""
    base = crear()
    fondo_limpio = fondo()
    reducido = base.resize((round(TAM * escala), round(TAM * escala)), Image.LANCZOS)
    mascara = Image.new("L", reducido.size, 0)
    ImageDraw.Draw(mascara).ellipse((0, 0, *reducido.size), fill=255)
    mascara = mascara.filter(ImageFilter.GaussianBlur(reducido.width * 0.04))
    margen = (TAM - reducido.width) // 2
    fondo_limpio.paste(reducido, (margen, margen), mascara)
    return fondo_limpio.resize((tam, tam), Image.LANCZOS)


def vista_previa(perfil: Image.Image) -> Image.Image:
    """La foto recortada en círculo (como en TikTok/YouTube) a 300 px y a 80 px."""
    hoja = Image.new("RGB", (520, 320), (245, 245, 245))
    for tam, x in ((300, 10), (80, 360)):
        foto = perfil.resize((tam, tam), Image.LANCZOS)
        mascara = Image.new("L", (tam * 4, tam * 4), 0)
        ImageDraw.Draw(mascara).ellipse((0, 0, tam * 4, tam * 4), fill=255)
        hoja.paste(foto, (x, 10), mascara.resize((tam, tam), Image.LANCZOS))
    return hoja


if __name__ == "__main__":
    perfil = crear()
    perfil.save(CARPETA / "perfil_1080.png")
    vista_previa(perfil).save(CARPETA / "vista_previa.png")
    youtube = crear_youtube()
    youtube.save(CARPETA / "perfil_youtube_800.png")
    vista_previa(youtube).save(CARPETA / "vista_previa_youtube.png")
    print("Creado:", CARPETA / "perfil_1080.png", "y", CARPETA / "perfil_youtube_800.png")
