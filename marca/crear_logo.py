"""Foto de perfil de «Cabeza Inquieta»: una cabeza de perfil dorada con una interrogación dentro y chispas encima.

Los colores y la letra son los de los vídeos (el azul noche y el dorado del cierre, la letra Lilita One de los
rótulos), para que el perfil y los Shorts se reconozcan como lo mismo. Sin texto: a 40 px no se leería.

Crea en esta carpeta:
  - perfil_1080.png          : foto de perfil para TikTok / Instagram (1080x1080)
  - perfil_youtube_800.png   : versión para YouTube (800x800, con margen para el recorte en círculo)
  - vista_previa*.png        : cómo se ven recortadas en círculo, en grande y en pequeño

Uso (desde la carpeta principal):  .venv\\Scripts\\python.exe marca\\crear_logo.py
"""
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

CARPETA = Path(__file__).resolve().parent
LETRA = CARPETA.parent / "menu" / "static" / "fuentes" / "LilitaOne-Regular.ttf"
TAM = 1080
DORADO = (255, 196, 0)
DORADO_CLARO = (255, 226, 110)
DORADO_OSCURO = (214, 138, 0)
BLANCO = (255, 250, 235)
FONDO_CENTRO = (34, 42, 66)
FONDO_BORDE = (8, 10, 18)


def fuente(tamano: int) -> ImageFont.FreeTypeFont:
    for nombre in (str(LETRA), "ariblk.ttf", "arialbd.ttf"):
        try:
            return ImageFont.truetype(nombre, tamano)
        except OSError:
            continue
    return ImageFont.load_default()


def fondo(ancho: int = TAM, alto: int = TAM) -> Image.Image:
    """Degradado radial azul noche (más claro en el centro), como el fondo del cierre de los vídeos."""
    peq = (max(2, ancho // 8), max(2, alto // 8))
    img = Image.new("RGB", peq)
    pix = img.load()
    cx, cy = peq[0] / 2, peq[1] / 2
    for y in range(peq[1]):
        for x in range(peq[0]):
            t = min(1.0, math.hypot((x - cx) / max(1.0, peq[0] / peq[1]), y - cy) / (peq[1] * 0.7))
            pix[x, y] = tuple(round(a + (b - a) * t) for a, b in zip(FONDO_CENTRO, FONDO_BORDE))
    return img.resize((ancho, alto), Image.BICUBIC)


def _silueta(tam: int) -> Image.Image:
    """Máscara de la cabeza de perfil, mirando a la derecha (dibujada a 4x y reducida, para bordes suaves)."""
    k = 4 * tam / 1000
    grande = Image.new("L", (round(1000 * k), round(1000 * k)), 0)
    d = ImageDraw.Draw(grande)
    p = lambda pts: [(x * k, y * k) for x, y in pts]  # noqa: E731
    d.ellipse(p([(205, 165), (745, 705)]), fill=255)  # el cráneo
    d.polygon(p([(640, 230), (712, 330), (742, 430), (752, 470), (808, 560), (800, 580), (752, 592), (762, 622),
                 (746, 640), (760, 664), (742, 690), (738, 735), (706, 760), (640, 768), (626, 815), (640, 905),
                 (360, 905), (372, 810), (300, 640)]), fill=255)  # la cara y el cuello
    return grande.resize((tam, tam), Image.LANCZOS)


def _degradado(tam: int, arriba, abajo) -> Image.Image:
    img = Image.new("RGB", (1, 256))
    for y in range(256):
        img.putpixel((0, y), tuple(round(a + (b - a) * y / 255) for a, b in zip(arriba, abajo)))
    return img.resize((tam, tam), Image.BICUBIC)


def icono(tam: int = TAM, fondo_img: Image.Image = None) -> Image.Image:
    """La cabeza dorada con la interrogación y las chispas, sobre el fondo (o el que se pase)."""
    img = (fondo_img or fondo(tam, tam)).convert("RGBA")
    mascara = _silueta(tam)
    # Halo dorado detrás de la cabeza
    halo = Image.new("RGBA", img.size, DORADO + (0,))
    halo.putalpha(mascara.filter(ImageFilter.GaussianBlur(tam * 0.035)).point(lambda v: v * 0.55))
    img = Image.alpha_composite(img, halo)
    # La cabeza: degradado dorado con un borde algo más oscuro
    cabeza = _degradado(tam, DORADO_CLARO, DORADO_OSCURO).convert("RGBA")
    cabeza.putalpha(mascara)
    img = Image.alpha_composite(img, cabeza)
    borde = ImageChops.subtract(mascara, mascara.filter(ImageFilter.MinFilter(max(3, tam // 120 * 2 + 1))))
    capa = Image.new("RGBA", img.size, DORADO_OSCURO + (0,))
    capa.putalpha(borde)
    img = Image.alpha_composite(img, capa)
    # La interrogación, del color del fondo, dentro del cráneo
    d = ImageDraw.Draw(img)
    f = fuente(round(tam * 0.40))
    caja = d.textbbox((0, 0), "?", font=f)
    cx, cy = tam * 0.475, tam * 0.435
    d.text((cx - (caja[0] + caja[2]) / 2, cy - (caja[1] + caja[3]) / 2), "?", font=f, fill=FONDO_BORDE + (255,))
    # Chispas encima de la cabeza: es una cabeza «inquieta»
    chispas = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dc = ImageDraw.Draw(chispas)
    centro = (tam * 0.475, tam * 0.435)
    for angulo, largo in ((-150, 0.075), (-118, 0.09), (-90, 0.10), (-62, 0.09), (-30, 0.075)):
        a = math.radians(angulo)
        r0 = tam * 0.315
        x0, y0 = centro[0] + math.cos(a) * r0, centro[1] + math.sin(a) * r0
        x1, y1 = centro[0] + math.cos(a) * (r0 + tam * largo), centro[1] + math.sin(a) * (r0 + tam * largo)
        dc.line((x0, y0, x1, y1), fill=BLANCO + (255,), width=max(2, round(tam * 0.022)))
        for x, y in ((x0, y0), (x1, y1)):
            r = tam * 0.011
            dc.ellipse((x - r, y - r, x + r, y + r), fill=BLANCO + (255,))
    brillo = chispas.filter(ImageFilter.GaussianBlur(tam * 0.012))
    img = Image.alpha_composite(Image.alpha_composite(img, brillo), chispas)
    return img.convert("RGB")


def crear() -> Image.Image:
    """Perfil de 1080: el icono algo reducido y bajado, para que las chispas no se corten en el círculo."""
    lienzo = fondo()
    dentro = icono(round(TAM * 0.86), fondo(round(TAM * 0.86), round(TAM * 0.86)))
    mascara = Image.new("L", dentro.size, 0)
    ImageDraw.Draw(mascara).ellipse((0, 0, *dentro.size), fill=255)
    mascara = mascara.filter(ImageFilter.GaussianBlur(dentro.width * 0.05))
    margen = (TAM - dentro.width) // 2
    lienzo.paste(dentro, (margen, margen + round(TAM * 0.03)), mascara)
    return lienzo


def crear_youtube(tam: int = 800) -> Image.Image:
    return crear().resize((tam, tam), Image.LANCZOS)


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
