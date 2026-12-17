"""Banner (imagen de cabecera) del canal de YouTube «Cabeza Inquieta».

Azul noche con interrogaciones tenues de fondo, la cabeza del logo, el nombre en dorado y lo que hay en el canal.
Mismos colores y letra que los vídeos y la foto de perfil.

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
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import crear_logo as logo

CARPETA = Path(__file__).resolve().parent
ANCHO, ALTO = 2048, 1152
SEGURA = (1235, 338)        # zona visible en todos los dispositivos
ESCRITORIO = (2048, 338)    # franja que suele verse en ordenador
NOMBRE = "CABEZA INQUIETA"
LEMA = "Acertijos · Historia · Fútbol · Actualidad"
LEMA_2 = "Un vídeo nuevo cada día"


def fuente(nombre: str, tamano: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(nombre, tamano)
    except OSError:
        return ImageFont.load_default()


def fondo_con_interrogaciones() -> Image.Image:
    """El fondo del logo con interrogaciones tenues repartidas (fuera del centro, para no tapar el texto)."""
    img = logo.fondo(ANCHO, ALTO).convert("RGBA")
    capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    azar = random.Random(7)  # siempre el mismo dibujo
    for _ in range(70):
        x, y = azar.randint(0, ANCHO), azar.randint(0, ALTO)
        if abs(x - ANCHO / 2) < 700 and abs(y - ALTO / 2) < 200:
            continue
        tam = azar.randint(40, 120)
        d.text((x, y), azar.choice("??!"), font=logo.fuente(tam), fill=logo.DORADO + (azar.randint(14, 34),),
               anchor="mm")
    return Image.alpha_composite(img, capa)


def crear() -> Image.Image:
    img = fondo_con_interrogaciones()
    alto_zona = SEGURA[1]
    y_zona = (ALTO - alto_zona) // 2
    # La cabeza a la izquierda del texto, dentro de la zona segura
    tam_icono = 250
    icono = logo.icono(tam_icono, img.crop((0, 0, tam_icono, tam_icono)).convert("RGB"))
    mascara = Image.new("L", (tam_icono, tam_icono), 0)
    ImageDraw.Draw(mascara).ellipse((8, 8, tam_icono - 8, tam_icono - 8), fill=255)
    mascara = mascara.filter(ImageFilter.GaussianBlur(18))

    f_nombre, f_lema, f_lema2 = logo.fuente(104), logo.fuente(42), logo.fuente(36)
    d = ImageDraw.Draw(img)
    ancho_texto = max(d.textlength(NOMBRE, font=f_nombre), d.textlength(LEMA, font=f_lema))
    separacion = 28
    x0 = (ANCHO - (tam_icono + separacion + ancho_texto)) / 2
    fondo_icono = img.crop((round(x0), y_zona + (alto_zona - tam_icono) // 2,
                            round(x0) + tam_icono, y_zona + (alto_zona - tam_icono) // 2 + tam_icono)).convert("RGB")
    icono = logo.icono(tam_icono, fondo_icono)
    img.paste(icono, (round(x0), y_zona + (alto_zona - tam_icono) // 2), mascara)

    xt = x0 + tam_icono + separacion
    # El nombre con una sombra dorada suave y un contorno oscuro (como los rótulos de los vídeos)
    sombra = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sombra).text((xt, y_zona + 52), NOMBRE, font=f_nombre, fill=logo.DORADO + (170,))
    img = Image.alpha_composite(img, sombra.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(img)
    d.text((xt, y_zona + 52), NOMBRE, font=f_nombre, fill=logo.DORADO, stroke_width=4,
           stroke_fill=logo.FONDO_BORDE)
    d.text((xt + 4, y_zona + 178), LEMA, font=f_lema, fill=logo.BLANCO)
    d.text((xt + 4, y_zona + 236), LEMA_2, font=f_lema2, fill=(150, 170, 210))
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
