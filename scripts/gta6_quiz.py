"""Quiz de GTA 6: Shorts de 3 preguntas con 3 opciones, de fácil a difícil, para que la gente comente.

Para cuando ya no quedan temas nuevos en gta6.py. Las preguntas son de las que sabe un jugador normal de GTA: lo
básico de GTA 6 (protagonistas, ciudad, lanzamiento…), sacado del material oficial de Rockstar
(salida/gta6/material.json), y lo básico de la saga (scripts/gta_saga.py: protagonistas, ciudades, años). Nada de
misiones ni detalles que no estén en ese material: se los inventaría. Un juez (Groq) descarta las ambiguas, las
mal resueltas y las demasiado difíciles, y las ordena de fácil a difícil. No se repiten (salida/_trabajo/gta6_quiz.json).

Las dos primeras se resuelven en el vídeo, con una cuenta atrás de 3 segundos. La tercera NO: se queda en pantalla
y se pide la respuesta en los comentarios (la solución queda guardada para que el agente conteste a quien acierte).
Todo va dibujado sobre planos de los tráileres (sin su audio) y capturas oficiales; después, la voz y el montaje
normales (paso 2 y paso 3, como los demás vídeos de GTA 6).

Uso:
    python scripts/gta6_quiz.py            # un quiz nuevo, montado
    python scripts/gta6_quiz.py --guion    # solo el guion (para revisarlo)
"""
import argparse
import json
import os
import random
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

import imageio_ffmpeg
from dotenv import load_dotenv
from PIL import Image, ImageDraw, ImageFont

import gta6
import paso1_guiones
import video_ia
from gta_saga import SAGA

load_dotenv()

HECHOS = Path("salida/_trabajo/gta6_quiz.json")
FUENTE = Path(__file__).resolve().parent.parent / "menu" / "static" / "fuentes" / "LilitaOne-Regular.ttf"
ANCHO, ALTO, FPS = gta6.ANCHO, gta6.ALTO, gta6.FPS
PREGUNTAS = 3
CUENTA = 3  # segundos para pensar
LETRAS = "ABC"
# Colores de la marca (neón): rosa, cian, fondo casi negro
ROSA, CIAN, FONDO, VERDE = (255, 46, 136), (0, 229, 255), (11, 11, 26), (57, 255, 140)
# Lo que más gente conoce de GTA 6 (protagonistas, la ciudad, el lanzamiento): de aquí salen sus preguntas. En el
# nivel difícil entran también los personajes secundarios y las zonas del mapa.
TEMAS_BASICOS = ["pareja", "jason", "lucia", "vicecity", "lanzamiento", "trailer", "ultimate"]
TEMAS_DIFICIL = TEMAS_BASICOS + ["cal", "raul", "boobie", "brian", "drequan", "cayos", "kalaga", "portgellhorn",
                                 "ambrosia", "grassrivers"]
# Cada quiz es de un nivel (se anuncia al empezar): el que ve uno fácil puede buscar uno difícil en el perfil.
# (dificultad mínima, máxima) según el juez, de 1 (lo sabe cualquiera que juegue a GTA) a 5 (solo un experto)
NIVELES = {
    "fácil": ((1, 2), "lo sabe casi cualquiera que haya jugado a algún GTA o visto un tráiler de GTA 6"),
    "medio": ((2, 3), "lo sabe quien ha jugado a varios GTA o sigue las novedades de GTA 6"),
    # el juez puntúa bajo: desde 2, y luego se cogen las más difíciles que haya
    "difícil": ((2, 4), "para fans de verdad: personajes secundarios, zonas del mapa, datos de cada entrega; pero "
                        "sin nada rebuscado"),
}
ORDEN_NIVELES = ["fácil", "medio", "difícil"]

INTROS = [
    "Quiz de GTA, nivel {nivel}. Tres preguntas, y la última te la dejo a ti.",
    "Nivel {nivel}: tres preguntas de GTA. ¿Llegas a la tercera?",
    "¿Cuánto sabes de GTA? Quiz de nivel {nivel}. Vamos allá.",
]
TITULOS = [
    "Quiz de GTA nivel {NIVEL}: ¿aciertas las 3?",
    "Quiz de GTA ({nivel}): solo los fans aciertan las 3",
    "¿Cuánto sabes de GTA? Quiz nivel {NIVEL}",
]
FINAL = ("¿Cuál es la buena? Déjame tu respuesta en los comentarios y dime cuántas has acertado. "
         "En mi perfil tienes más quiz de otras dificultades.")

PROMPT = """Eres guionista de un canal español de YouTube Shorts sobre GTA 6 y la saga GTA. Escribe {cantidad}
preguntas de QUIZ de NIVEL {nivel_mayus}: {nivel_texto}. Usa SOLO el MATERIAL que te paso.
- Preguntas sobre protagonistas, ciudades, quién es quién, en qué año salió cada GTA, cómo se llama el perro de
  Franklin… NADA de detalles rebuscados (nombres de DJ, de esposas, de emisoras, de canciones, precios, fechas
  exactas de precarga), ni siquiera en el nivel difícil.
- Mezcla: al menos {minimo_gta6} sobre GTA 6 (fuente: la clave de su TEMA, la palabra que va detrás de «TEMA»,
  o "gta6" si sale de lo GENERAL) y el resto sobre la saga (fuente: "saga").
- La respuesta correcta tiene que estar dicha tal cual en el material de su fuente. No inventes nada: ni misiones,
  ni escenas, ni personajes que no estén en el material.
- Corta y clara (máx. 12 palabras), en español de España, terminada en «?».
- 3 opciones MUY cortas (1 a 4 palabras). Las dos incorrectas, plausibles y del mismo tipo (personajes con
  personajes, ciudades con ciudades, años con años), y que según el material NO sean la respuesta. Una sola correcta.
- "explicacion": una frase de fan (6 a 12 palabras) que confirma la respuesta. Nunca digas «según el material».
- "dificultad": de 1 (lo sabe casi cualquiera que juegue a GTA) a 5 (solo un experto). Para este nivel, entre
  {dif_min} y {dif_max}.
- No repitas ninguna de las YA HECHAS (ni otra con la misma respuesta sobre el mismo dato).
Responde SOLO con JSON: {{"preguntas": [{{"fuente": "saga o la clave del tema", "pregunta": "…?",
"opciones": ["…", "…", "…"], "correcta": 0, "explicacion": "…", "dificultad": 2}}]}}"""

PROMPT_JUEZ = """Eres un juez exigente de preguntas de quiz sobre GTA. Para cada pregunta te paso su MATERIAL, las 3
opciones y cuál es la correcta según quien la escribió. Decide:
- "correcta_ok": true solo si el material dice claramente que la opción marcada es la respuesta.
- "una_sola": true solo si ninguna de las otras dos opciones podría ser también correcta según el material o según
  lo que sabe cualquier jugador de GTA.
- "dificultad": de 1 (lo sabe casi cualquiera que juegue a GTA) a 5 (solo un experto que se ha leído todo).
Responde SOLO con JSON: {"juicios": [{"n": 1, "correcta_ok": true, "una_sola": true, "dificultad": 2}]}"""


def hechos() -> list:
    try:
        return json.loads(HECHOS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def _limpio(texto) -> str:
    return gta6._limpio(texto)


def _sin_tildes(texto: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")


def material_de(fuente: str) -> str:
    """El texto que respalda una pregunta: los datos de la saga, el texto oficial de su tema de GTA 6 o, si no se
    sabe el tema («gta6»), lo general y los temas básicos."""
    if fuente == "saga":
        return SAGA
    datos = gta6.material()
    claves = [fuente] if fuente in datos["temas"] else [c for c in TEMAS_BASICOS if c in datos["temas"]]
    return f"GENERAL: {datos['general']}\n\n" + "\n\n".join(
        f"{datos['temas'][c]['nombre'].upper()}: {datos['temas'][c]['texto']}" for c in claves)


def _ambigua(q: dict) -> bool:
    """¿Alguna opción incorrecta sale también en el texto del tema de GTA 6? Entonces podría ser correcta (dos DJ,
    dos socios…). En la saga, y en las generales de GTA 6, no sirve (salen todos los nombres): eso lo mira el juez."""
    if q["fuente"] not in gta6.material()["temas"]:
        return False
    texto = _sin_tildes(gta6.material()["temas"][q["fuente"]]["texto"])
    return any(i != q["correcta"] and _sin_tildes(o) in texto for i, o in enumerate(q["opciones"]))


def _validas(respuesta: str, fuentes: list) -> list:
    try:
        lista = json.loads(respuesta).get("preguntas", [])
    except (ValueError, AttributeError):
        return []
    ya = {paso1_guiones.slug(q["pregunta"]) for quiz in hechos() for q in quiz.get("preguntas", [])}
    buenas = []
    for q in lista if isinstance(lista, list) else []:
        if not isinstance(q, dict):
            continue
        pregunta, explicacion = _limpio(q.get("pregunta")), _limpio(q.get("explicacion"))
        opciones = [_limpio(o).rstrip(".") for o in q.get("opciones") or []][:3]
        try:
            correcta = int(q.get("correcta"))
        except (TypeError, ValueError):
            continue
        fuente = str(q.get("fuente") or "").strip().lower()
        if fuente not in fuentes:  # la IA a veces pone «tema» o el nombre: se toma como pregunta general de GTA 6
            fuente = "gta6"
        q["fuente"] = fuente
        if (not pregunta.endswith("?") or len(pregunta.split()) > 16
                or len(opciones) != 3 or len({o.lower() for o in opciones}) != 3 or not 0 <= correcta <= 2
                or any(not o or len(o.split()) > 5 for o in opciones) or not explicacion
                or re.search(r"material|oficialmente|seg[uú]n (rockstar|la fuente)", explicacion, re.I)
                or len(explicacion.split()) > 16 or paso1_guiones.slug(pregunta) in ya):
            continue
        candidata = {"fuente": q["fuente"], "pregunta": pregunta, "opciones": opciones, "correcta": correcta,
                     "explicacion": explicacion}
        if _ambigua(candidata):
            print(f"  descartada (otra opción también podría valer): {pregunta}")
            continue
        buenas.append(candidata)
    return buenas


def _juzgar(api_key: str, modelo: str, candidatas: list, nivel: str) -> list:
    """Las que el juez da por bien resueltas, sin ambigüedad y de la dificultad del nivel, con su dificultad."""
    dif_min, dif_max = NIVELES[nivel][0]
    lista = "\n\n".join(
        f"{n}. MATERIAL: {material_de(q['fuente'])}\n   PREGUNTA: {q['pregunta']}\n   OPCIONES: "
        + " | ".join(q["opciones"]) + f"\n   CORRECTA: {q['opciones'][q['correcta']]}"
        for n, q in enumerate(candidatas, 1))
    try:
        juicios = json.loads(paso1_guiones.llamar_groq(api_key, modelo, PROMPT_JUEZ, lista)).get("juicios", [])
    except (ValueError, AttributeError):
        return []
    buenas = []
    for j in juicios if isinstance(juicios, list) else []:
        try:
            q = candidatas[int(j["n"]) - 1]
            dificultad = int(j.get("dificultad") or 5)
        except (KeyError, ValueError, TypeError, IndexError):
            continue
        bien = j.get("correcta_ok") is True and j.get("una_sola") is True
        if bien and dif_min <= dificultad <= dif_max:
            buenas.append({**q, "dificultad": dificultad})
        else:
            print(f"  descartada por el juez ({'dudosa' if not bien else f'dificultad {dificultad}'}): "
                  f"{q['pregunta']}")
    return buenas


def escribir_preguntas(nivel: str) -> list:
    """3 preguntas comprobadas del nivel, al menos una de GTA 6, de menos a más difícil. Hasta 3 rondas."""
    datos = gta6.material()
    api_key = os.getenv("GROQ_API_KEY", "")
    if not api_key:
        raise RuntimeError("falta GROQ_API_KEY en el archivo .env")
    modelo = os.getenv("MODELO") or paso1_guiones.MODELO_POR_DEFECTO
    (dif_min, dif_max), nivel_texto = NIVELES[nivel]
    temas = [c for c in (TEMAS_DIFICIL if nivel == "difícil" else TEMAS_BASICOS) if c in datos["temas"]]
    material = "\n\n".join(f"TEMA {c} — {datos['temas'][c]['nombre'].upper()}: {datos['temas'][c]['texto']}"
                           for c in temas)
    ya = "\n".join(f"- {q['pregunta']} → {q['respuesta']}" for quiz in hechos()[-60:]
                   for q in quiz.get("preguntas", [])) or "- (ninguna)"
    elegidas = []
    for ronda in range(1, 4):
        try:
            candidatas = _validas(paso1_guiones.llamar_groq(
                api_key, modelo, PROMPT.format(cantidad=6, minimo_gta6=2, nivel_mayus=nivel.upper(),
                                               nivel_texto=nivel_texto, dif_min=dif_min, dif_max=dif_max),
                f"MATERIAL OFICIAL DE GTA 6:\nGENERAL: {datos['general']}\n\n{material}\n\n"
                f"MATERIAL DE LA SAGA (fuente \"saga\"):\n{SAGA}\n\nYA HECHAS:\n{ya}"), temas + ["saga"])
            candidatas = _juzgar(api_key, modelo, candidatas, nivel) if candidatas else []
        except Exception as error:  # noqa: BLE001
            print(f"  ronda {ronda}: la IA ha fallado ({error})")
            continue
        for q in candidatas:
            respuestas = {(e["fuente"], _sin_tildes(e["opciones"][e["correcta"]])) for e in elegidas}
            if (q["fuente"], _sin_tildes(q["opciones"][q["correcta"]])) not in respuestas:
                elegidas.append(q)
        de_gta6 = [q for q in elegidas if q["fuente"] != "saga"]
        if len(elegidas) >= PREGUNTAS and de_gta6:
            break
        print(f"  ronda {ronda}: {len(elegidas)} preguntas válidas ({len(de_gta6)} de GTA 6); se piden más")
    de_gta6 = [q for q in elegidas if q["fuente"] != "saga"]
    if not de_gta6 or len(elegidas) < PREGUNTAS:
        raise RuntimeError(f"solo hay {len(elegidas)} preguntas válidas ({len(de_gta6)} de GTA 6)")
    # Una de GTA 6 seguro, y el resto, las más fáciles (en el difícil, las más difíciles); se ordenan de menos a más
    # difícil (la más difícil, la de los comentarios)
    elegidas.sort(key=lambda q: -q["dificultad"] if nivel == "difícil" else q["dificultad"])
    de_gta6.sort(key=lambda q: -q["dificultad"] if nivel == "difícil" else q["dificultad"])
    tres = [de_gta6[0]] + [q for q in elegidas if q is not de_gta6[0]][:PREGUNTAS - 1]
    tres.sort(key=lambda q: q["dificultad"])
    for q in tres:  # la correcta, en un sitio al azar (la IA tiende a ponerla la primera)
        buena = q["opciones"][q["correcta"]]
        random.shuffle(q["opciones"])
        q["correcta"] = q["opciones"].index(buena)
    return tres


def _numero() -> int:
    return len(hechos()) + 1


def nivel_siguiente() -> str:
    """Por turnos: fácil, medio, difícil, fácil… (así en el perfil siempre hay de todos)."""
    ultimo = next((q.get("nivel") for q in reversed(hechos()) if q.get("nivel") in ORDEN_NIVELES), "difícil")
    return ORDEN_NIVELES[(ORDEN_NIVELES.index(ultimo) + 1) % len(ORDEN_NIVELES)]


def _capturas_de(fuente: str) -> tuple:
    """(tema, capturas): las del tema de la pregunta o, si es de la saga, las de un tema básico de GTA 6."""
    temas = gta6.material()["temas"]
    tema = fuente if fuente in temas else random.choice([c for c in TEMAS_BASICOS if c in temas])
    return tema, gta6.capturas(temas[tema])


def guion_de(preguntas: list, numero: int, nivel: str) -> dict:
    datos = gta6.material()
    trailer = [pl for pl in gta6.planos_para_elegir() if pl.get("accion")] or gta6.planos_para_elegir()
    neutros = gta6.planos_para_elegir()
    escenas = [{"narracion": random.choice(INTROS).format(nivel=nivel), "visual": f"trailer:{trailer[0]['id']}"}]
    usados = lambda: {e["visual"].split(":")[-1] for e in escenas}  # noqa: E731
    for i, q in enumerate(preguntas, 1):
        opciones = q["opciones"]
        ultima = i == len(preguntas)
        decir = f"{q['pregunta']} ¿{opciones[0]}, {opciones[1]} o {opciones[2]}?"
        plano = next((pl for pl in neutros if pl["id"] not in usados()), neutros[0])
        tarjeta_pregunta = {"tipo": "pregunta", "n": i, "de": len(preguntas), "pregunta": q["pregunta"],
                            "opciones": opciones, "nivel": nivel}
        if ultima:  # la última no se resuelve: la respuesta, en los comentarios
            escenas.append({"narracion": f"Y la última. {decir}", "visual": f"trailer:{plano['id']}",
                            "sin_subtitulos": True, "quiz": tarjeta_pregunta})
            final = next((pl for pl in trailer[1:] if pl["id"] not in usados()), trailer[0])
            escenas.append({"narracion": FINAL, "visual": f"trailer:{final['id']}", "sin_subtitulos": True,
                            "quiz": {**tarjeta_pregunta, "tipo": "final"}})
            continue
        escenas.append({"narracion": decir, "visual": f"trailer:{plano['id']}", "espera_s": CUENTA,
                        "sin_subtitulos": True, "quiz": tarjeta_pregunta})
        tema_foto, fotos = _capturas_de(q["fuente"])
        escenas.append({"narracion": f"¡{opciones[q['correcta']]}! {q['explicacion']}",
                        "visual": random.choice(fotos).name if fotos else "",
                        "tema": tema_foto, "sin_subtitulos": True,
                        "quiz": {**tarjeta_pregunta, "tipo": "respuesta", "correcta": q["correcta"]}})
    escenas = [{"numero": n, **e} for n, e in enumerate(escenas, 1)]
    return {
        "fecha": date.today().isoformat(), "anio_evento": None, "evento": f"Quiz de GTA n.º {numero} ({nivel})",
        "idioma": "es",
        "titulo": TITULOS[(numero - 1) % len(TITULOS)].format(nivel=nivel, NIVEL=nivel.upper()),
        "palabras": paso1_guiones.contar_palabras(escenas),
        "escenas": escenas, "nombre_corto": f"GTA6 quiz {numero}", "gancho": f"NIVEL {nivel.upper()}",
        "musica": "epico", "hashtags": ["#GTA6", "#GTAVI", "#GTA", "#Quiz"], "nivel_quiz": nivel,
        "pregunta": FINAL, "palabras_clave": [], "fuentes": [datos["fuente"]], "sin_respaldo": [],
        "verificado": True, "modelo": os.getenv("MODELO") or paso1_guiones.MODELO_POR_DEFECTO,
        "clips_propios": {"origen": "material oficial de Rockstar Games", "quiz": numero},
        "credito": "Imágenes y tráileres: Rockstar Games (material oficial de prensa)", "estilo": "fotos",
    }


# --- Tarjetas ----------------------------------------------------------------------------------------

def _fuente(tamano: int):
    return ImageFont.truetype(str(FUENTE), tamano)


def _lineas(draw, texto: str, fuente, ancho: int) -> list:
    palabras, lineas, actual = texto.split(), [], ""
    for p in palabras:
        prueba = f"{actual} {p}".strip()
        if draw.textlength(prueba, font=fuente) <= ancho or not actual:
            actual = prueba
        else:
            lineas.append(actual)
            actual = p
    return lineas + ([actual] if actual else [])


def _neon(draw, caja, color, radio=36, grosor=6):
    for extra, alfa in ((14, 50), (8, 90), (0, 255)):  # brillo alrededor del borde
        x0, y0, x1, y1 = caja
        draw.rounded_rectangle((x0 - extra, y0 - extra, x1 + extra, y1 + extra), radio + extra,
                               outline=(*color, alfa), width=grosor)


def tarjeta(quiz: dict, destino: Path) -> None:
    """La tarjeta del quiz (PNG transparente a pantalla completa): la pregunta y sus 3 opciones; en la respuesta,
    la buena en verde y las otras apagadas."""
    lienzo = Image.new("RGBA", (ANCHO, ALTO), (0, 0, 0, 0))
    draw = ImageDraw.Draw(lienzo)
    respuesta = quiz["tipo"] == "respuesta"
    x0, x1, y0 = 70, ANCHO - 70, 360
    f_cab, f_preg, f_op = _fuente(54), _fuente(70), _fuente(62)
    lineas = _lineas(draw, quiz["pregunta"], f_preg, x1 - x0 - 80)
    alto_preg = len(lineas) * 84
    y_op = y0 + 130 + alto_preg + 30
    alto_total = y_op - y0 + 3 * 150 + 20
    draw.rounded_rectangle((x0, y0, x1, y0 + alto_total), 36, fill=(*FONDO, 215))
    _neon(draw, (x0, y0, x1, y0 + alto_total), ROSA)
    if quiz["tipo"] == "final":
        cabecera, color_cab = "¡RESPONDE EN COMENTARIOS!", ROSA
    else:
        cabecera, color_cab = ("RESPUESTA" if respuesta else "PREGUNTA") + f" {quiz['n']}/{quiz['de']}", CIAN
        if quiz.get("nivel"):
            cabecera += f" · {quiz['nivel'].upper()}"
    draw.text((ANCHO // 2, y0 + 70), cabecera, font=f_cab, fill=(*color_cab, 255), anchor="mm")
    for i, linea in enumerate(lineas):
        draw.text((ANCHO // 2, y0 + 150 + i * 84), linea, font=f_preg, fill=(255, 255, 255, 255), anchor="mm")
    for i, opcion in enumerate(quiz["opciones"]):
        ya, yb = y_op + i * 150, y_op + i * 150 + 120
        buena = respuesta and i == quiz.get("correcta")
        apagada = respuesta and not buena
        color = VERDE if buena else CIAN
        draw.rounded_rectangle((x0 + 40, ya, x1 - 40, yb), 60,
                               fill=(*((20, 70, 40) if buena else FONDO), 235 if not apagada else 150))
        draw.rounded_rectangle((x0 + 40, ya, x1 - 40, yb), 60, outline=(*color, 90 if apagada else 255), width=5)
        draw.ellipse((x0 + 60, ya + 15, x0 + 150, ya + 105), fill=(*color, 90 if apagada else 255))
        draw.text((x0 + 105, ya + 60), LETRAS[i], font=_fuente(56), fill=(*FONDO, 255), anchor="mm")
        texto = opcion if draw.textlength(opcion, font=f_op) < x1 - x0 - 260 else opcion[:28] + "…"
        draw.text((x0 + 180, ya + 60), texto, font=f_op,
                  fill=(255, 255, 255, 110 if apagada else 255), anchor="lm")
    if quiz["tipo"] == "final":  # que vayan al perfil a por los de otros niveles
        ya = y0 + alto_total + 50
        texto = "Más quiz fácil, medio y difícil en mi perfil"
        f_pie = _fuente(50)
        ancho_txt = draw.textlength(texto, font=f_pie)
        draw.rounded_rectangle((ANCHO // 2 - ancho_txt / 2 - 40, ya, ANCHO // 2 + ancho_txt / 2 + 40, ya + 100), 50,
                               fill=(*ROSA, 235))
        draw.text((ANCHO // 2, ya + 52), texto, font=f_pie, fill=(255, 255, 255, 255), anchor="mm")
    destino.parent.mkdir(parents=True, exist_ok=True)
    lienzo.save(destino)


def numero_cuenta(n: int, destino: Path) -> None:
    lienzo = Image.new("RGBA", (ANCHO, ALTO), (0, 0, 0, 0))
    draw = ImageDraw.Draw(lienzo)
    cx, cy, r = ANCHO // 2, 1480, 120
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(*FONDO, 220))
    for extra, alfa in ((16, 60), (8, 110), (0, 255)):
        draw.ellipse((cx - r - extra, cy - r - extra, cx + r + extra, cy + r + extra), outline=(*ROSA, alfa), width=8)
    draw.text((cx, cy + 4), str(n), font=_fuente(170), fill=(255, 255, 255, 255), anchor="mm")
    lienzo.save(destino)


# --- Planos ------------------------------------------------------------------------------------------

def _ffmpeg(argumentos: list) -> None:
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", *argumentos], check=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def preparar_planos(ruta_guion: Path) -> None:
    """Un clip por escena (de la duración de su voz, más la cuenta atrás), con la tarjeta del quiz dibujada."""
    nombre = ruta_guion.stem
    guion = json.loads(ruta_guion.read_text(encoding="utf-8"))
    datos = gta6.material()
    audio = json.loads((Path("salida/audio") / nombre / "escenas.json").read_text(encoding="utf-8"))
    por_numero = {e["numero"]: e for e in audio["escenas"]}
    carpeta = video_ia.carpeta_clips(nombre)
    for viejo in carpeta.glob("escena_*"):
        viejo.unlink()
    trabajo = carpeta / "_quiz"
    trabajo.mkdir(parents=True, exist_ok=True)
    de_trailer = gta6.planos()
    for e in guion["escenas"]:
        a = por_numero[e["numero"]]
        tiempos = a.get("palabras_tiempos", [])
        fin_voz = (tiempos[-1]["fin_s"] - a["inicio_s"]) if tiempos else a["duracion_s"]
        espera = float(e.get("espera_s") or 0)
        segundos = a["duracion_s"] + 1.0 + espera
        destino = carpeta / f"escena_{e['numero']:02d}.mp4"
        base = trabajo / f"base_{e['numero']:02d}.mp4" if e.get("quiz") else destino
        ident = str(e.get("visual", "")).split("trailer:", 1)[-1] if str(e.get("visual", "")).startswith("trailer:") else ""
        if ident in de_trailer:
            gta6.trozo_de_trailer(de_trailer[ident], base, segundos, de_trailer)
        else:
            fotos = {f.name: f for f in gta6.capturas(datos["temas"][e.get("tema") or "vicecity"])}
            imagen = fotos.get(e.get("visual")) or next(iter(fotos.values()))
            gta6.plano(imagen, base, segundos, e["numero"] % 2 == 1)
        if not e.get("quiz"):
            print(f"  plano {e['numero']}: {e['visual']}")
            continue
        png = trabajo / f"tarjeta_{e['numero']:02d}.png"
        tarjeta(e["quiz"], png)
        entradas, filtro, ultima = ["-i", str(base), "-loop", "1", "-i", str(png)], "[0:v][1:v]overlay=0:0:shortest=1[v1]", "v1"
        if espera:
            inicio = fin_voz + 0.2
            for k in range(int(espera)):
                cifra = trabajo / f"cuenta_{int(espera) - k}.png"
                if not cifra.exists():
                    numero_cuenta(int(espera) - k, cifra)
                entradas += ["-loop", "1", "-i", str(cifra)]
                filtro += (f";[{ultima}][{2 + k}:v]overlay=0:0:shortest=1:"
                           f"enable='between(t,{inicio + k:.2f},{inicio + k + 1:.2f})'[v{k + 2}]")
                ultima = f"v{k + 2}"
        _ffmpeg([*entradas, "-filter_complex", filtro, "-map", f"[{ultima}]", "-t", f"{segundos:.3f}",
                 "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                 "-an", str(destino)])
        print(f"  plano {e['numero']}: {e['quiz']['tipo']} {e['quiz']['n']} sobre {e['visual']}")


def montar(ruta: Path) -> None:
    gta6.ejecutar("paso2_audio.py", str(ruta), "--forzar")
    preparar_planos(ruta)
    gta6.ejecutar("paso3_video.py", str(Path("salida/audio") / ruta.stem), "--forzar")


def crear(solo_guion: bool = False, nivel: str = "") -> Path:
    numero = _numero()
    nivel = nivel or nivel_siguiente()
    print(f"· Quiz de GTA n.º {numero} · nivel {nivel}")
    preguntas = escribir_preguntas(nivel)
    guion = guion_de(preguntas, numero, nivel)
    ruta = paso1_guiones.CARPETA_SALIDA / f"{guion['fecha']}_gta6_quiz{numero:03d}_es.json"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(guion, ensure_ascii=False, indent=2), encoding="utf-8")
    for q in preguntas:
        print(f"  {q['pregunta']} → {q['opciones'][q['correcta']]}  ({' / '.join(q['opciones'])})")
    if not solo_guion:
        montar(ruta)
        gta6.apuntar_planos(ruta)
    lista = hechos()
    lista.append({"numero": numero, "fecha": guion["fecha"], "guion": ruta.stem, "nivel": nivel,
                  # la de la última pregunta no sale en el vídeo: el agente la usa para contestar en comentarios
                  "preguntas": [{"fuente": q["fuente"], "pregunta": q["pregunta"], "opciones": q["opciones"],
                                 "respuesta": q["opciones"][q["correcta"]], "en_comentarios": i == len(preguntas),
                                 "explicacion": q["explicacion"]} for i, q in enumerate(preguntas, 1)]})
    HECHOS.parent.mkdir(parents=True, exist_ok=True)
    HECHOS.write_text(json.dumps(lista, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  guion: {ruta} · «{guion['titulo']}»")
    return ruta


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Quiz de GTA 6 con el material oficial de Rockstar Games")
    parser.add_argument("--guion", action="store_true", help="solo el guion, sin voz ni vídeo")
    parser.add_argument("--rehacer", type=Path, help="rehace voz, planos y vídeo de ese guion")
    parser.add_argument("--nivel", choices=ORDEN_NIVELES, default="", help="por defecto, el que toca por turno")
    args = parser.parse_args(argv)
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(errors="replace")
    try:
        if args.rehacer:
            montar(args.rehacer)
        else:
            crear(args.guion, args.nivel)
    except Exception as error:  # noqa: BLE001
        print(f"[error] {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
