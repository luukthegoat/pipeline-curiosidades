"""Banner (imagen de cabecera) del canal de YouTube «Neon y Gasolina».

Estilo neón de los 80: sol a rayas sobre el horizonte, suelo en cuadrícula y el nombre en neón.

YouTube pide 2048x1152 y enseña un trozo distinto en cada pantalla:
  - TV: la imagen entera
  - Ordenador: una franja central de 2048x338 (más o menos, según el ancho)
  - Móvil: solo la zona segura central de 1235x338
Por eso el nombre y el lema van dentro de la zona segura; fuera solo hay decoración.

Crea en esta carpeta:
  - banner_youtube.png         : el banner para subir
  - vista_previa_banner.png    : cómo se ve en TV, ordenador y móvil

Uso (desde la carpeta principal):  .venv\\Scripts\\python.exe marca\\crear_banner.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import crear_logo as logo

CARPETA = Path(__file__).resolve().parent
ANCHO, ALTO = 2048, 1152
SEGURA = (1235, 338)        # zona visible en todos los dispositivos
ESCRITORIO = (2048, 338)    # franja que suele verse en ordenador
NOMBRE = "NEON Y GASOLINA"
LEMA = "GTA 6 · secretos, trucos y easter eggs cada día"
HORIZONTE = ALTO // 2 + 120


def fuente(nombre: str, tamano: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(nombre, tamano)
    except OSError:
        return ImageFont.load_default()


def cielo() -> Image.Image:
    """Degradado vertical: morado muy oscuro arriba, magenta cerca del horizonte."""
    img = Image.new("RGB", (ANCHO, ALTO))
    d = ImageDraw.Draw(img)
    arriba, horizonte, suelo = (10, 4, 24), (92, 18, 92), (14, 6, 28)
    for y in range(ALTO):
        if y < HORIZONTE:
            t = (y / HORIZONTE) ** 1.6
            color = tuple(round(a + (b - a) * t) for a, b in zip(arriba, horizonte))
        else:
            t = min(1.0, (y - HORIZONTE) / (ALTO - HORIZONTE) * 2)
            color = tuple(round(a + (b - a) * t) for a, b in zip(horizonte, suelo))
        d.line([(0, y), (ANCHO, y)], fill=color)
    return img


def sol(img: Image.Image) -> Image.Image:
    """Sol retro a rayas, medio hundido en el horizonte, de naranja a rosa."""
    radio, cx = 330, ANCHO // 2
    cy = HORIZONTE - 40
    capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    for y in range(cy - radio, HORIZONTE):
        t = (y - (cy - radio)) / (2 * radio)
        color = (255, round(200 - 150 * t), round(60 + 90 * t))
        mitad = (radio ** 2 - (y - cy) ** 2) ** 0.5
        # Rayas horizontales cada vez más anchas hacia abajo
        franja = (y - (cy - radio)) % 46
        if y > cy - radio * 0.2 and franja < 6 + 18 * t:
            continue
        d.line([(cx - mitad, y), (cx + mitad, y)], fill=color + (255,))
    halo = capa.filter(ImageFilter.GaussianBlur(60))
    resultado = Image.alpha_composite(img.convert("RGBA"), halo)
    return Image.alpha_composite(resultado, capa)


def cuadricula(img: Image.Image) -> Image.Image:
    """Suelo en cuadrícula de neón en perspectiva."""
    capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    fuga = (ANCHO / 2, HORIZONTE - 60)
    for i in range(-24, 25):  # líneas que van al punto de fuga
        x_abajo = ANCHO / 2 + i * 150
        d.line([(x_abajo, ALTO), (fuga[0] + (x_abajo - fuga[0]) * 0.06, HORIZONTE)], fill=logo.CIAN + (170,), width=3)
    y, paso = HORIZONTE, 8
    while y < ALTO:  # líneas horizontales, más separadas cuanto más cerca
        d.line([(0, y), (ANCHO, y)], fill=logo.ROSA + (170,), width=3)
        y += paso
        paso *= 1.32
    resultado = Image.alpha_composite(img, capa.filter(ImageFilter.GaussianBlur(6)))
    return Image.alpha_composite(resultado, capa)


def crear() -> Image.Image:
    img = sol(cielo())
    img = cuadricula(img)
    # Una banda oscura detrás del texto (en la zona segura) para que se lea bien sobre el sol
    banda = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(banda).rounded_rectangle(
        ((ANCHO - SEGURA[0]) / 2 + 10, (ALTO - SEGURA[1]) / 2 + 14, (ANCHO + SEGURA[0]) / 2 - 10,
         (ALTO + SEGURA[1]) / 2 - 14), radius=40, fill=(8, 4, 18, 165))
    img = Image.alpha_composite(img, banda.filter(ImageFilter.GaussianBlur(8)))

    d = ImageDraw.Draw(img)
    for tamano in range(150, 60, -4):  # el nombre, lo más grande que quepa en la zona segura
        f_nombre = fuente("ariblk.ttf", tamano)
        if d.textlength(NOMBRE, font=f_nombre) <= SEGURA[0] - 120:
            break
    f_lema = fuente("segoeuib.ttf", round(tamano * 0.34))
    ancho_nombre = d.textlength(NOMBRE, font=f_nombre)
    x = (ANCHO - ancho_nombre) / 2
    y = ALTO / 2 - tamano * 0.78

    def nombre(dd, color, fino=False):
        dd.text((x, y), NOMBRE, font=f_nombre, fill=(255, 255, 255, 255) if fino else color,
                stroke_width=2 if fino else 6, stroke_fill=color)

    img = logo.neon(img, nombre, logo.ROSA, logo.BLANCO_ROSA)
    d = ImageDraw.Draw(img)
    ancho_lema = d.textlength(LEMA, font=f_lema)
    d.text(((ANCHO - ancho_lema) / 2, y + tamano * 1.22), LEMA, font=f_lema, fill=logo.CIAN)
    return img.convert("RGB")


def vista_previa(banner: Image.Image) -> Image.Image:
    """Tres recortes: TV (entera), ordenador (franja) y móvil (zona segura)."""
    escala = 0.3
    tv = banner.resize((round(ANCHO * escala), round(ALTO * escala)), Image.LANCZOS)

    def recorte(ancho, alto):
        x0, y0 = (ANCHO - ancho) // 2, (ALTO - alto) // 2
        parte = banner.crop((x0, y0, x0 + ancho, y0 + alto))
        return parte.resize((round(ancho * escala), round(alto * escala)), Image.LANCZOS)

    pc, movil = recorte(*ESCRITORIO), recorte(*SEGURA)
    hoja = Image.new("RGB", (tv.width + 40, tv.height + pc.height + movil.height + 160), (245, 245, 245))
    d = ImageDraw.Draw(hoja)
    f = fuente("segoeui.ttf", 18)
    y = 10
    for titulo, parte in (("TV (imagen entera)", tv), ("Ordenador", pc), ("Móvil (zona segura)", movil)):
        d.text((20, y), titulo, font=f, fill=(40, 40, 40))
        hoja.paste(parte, (20, y + 26))
        y += parte.height + 50
    return hoja


if __name__ == "__main__":
    banner = crear()
    banner.save(CARPETA / "banner_youtube.png", optimize=True)
    vista_previa(banner).save(CARPETA / "vista_previa_banner.png")
    print("Creado:", CARPETA / "banner_youtube.png",
          f"({(CARPETA / 'banner_youtube.png').stat().st_size / 1024 / 1024:.1f} MB)")
