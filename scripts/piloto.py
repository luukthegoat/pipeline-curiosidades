"""Piloto automático: nada más encender el ordenador, hace y publica solo los vídeos del día.

Cada día, como mucho una vez cada uno:
  1. La EFEMÉRIDE de hoy (algo que pasó tal día como hoy), con dibujos. Se publica en cuanto está hecha: es del día.
  2. Un ACERTIJO con cuenta atrás, con dibujos.
  3. Un vídeo de FÚTBOL: la noticia de fútbol del día (algo que ya ha pasado, nunca previas ni rumores), con dibujos.
  4. Dos de ACTUALIDAD de España o geopolítica (con el radar y las salvaguardas de piloto_actualidad.py): una por
     la mañana o a mediodía y otra por la tarde, para que cada una sea de lo último.
En total, 5 vídeos al día. Es el único piloto: el antiguo «piloto de actualidad» queda dentro de este.

Cada vídeo se publica a su MEJOR HORA (FRANJAS): se sube a YouTube ya programado, así sale a su hora aunque el
ordenador esté apagado. Si su franja ya ha pasado, va a la siguiente franja buena del día; si no queda ninguna, ya.

Salvaguarda: un vídeo con datos (efeméride, fútbol) solo se publica si el verificador no marcó ninguna frase sin
respaldo; si marcó alguna, se intenta con otro tema y, si tampoco, queda en «Mis vídeos» esperando tu revisión.

La configuración está en piloto.json (se cambia desde el menú → Ajustes → Piloto automático).

Uso:
    python scripts/piloto.py             # hace lo que falte de hoy (si el piloto está activado)
    python scripts/piloto.py --ahora     # lo hace aunque esté desactivado
    python scripts/piloto.py --solo acertijo
    python scripts/piloto.py activar     # arranque con Windows + tarea diaria
    python scripts/piloto.py desactivar
"""
import argparse
import ctypes
import json
import os
import re
import socket
import sys
import time
import traceback
from datetime import date, datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
os.chdir(RAIZ)
for _flujo in (sys.stdout, sys.stderr):
    if hasattr(_flujo, "reconfigure"):
        _flujo.reconfigure(errors="replace")

import avisos  # noqa: E402
import canal  # noqa: E402  (el nombre del canal, para los avisos)
import paso3_video  # noqa: E402
import piloto_actualidad as pa  # noqa: E402  (registro, ejecución de pasos y tareas de Windows)

CONFIG = RAIZ / "piloto.json"
ESTADO = RAIZ / "salida" / "_trabajo" / "piloto_estado.json"
CERROJO = RAIZ / "salida" / "_trabajo" / "piloto.lock"
TAREA = "Mente Inquieta - piloto automatico"
ACCESO = Path(os.getenv("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs/Startup/MenteInquieta67 piloto.lnk"
TIPOS = {"efemeride": "Efeméride del día", "acertijo": "Acertijo", "futbol": "Fútbol", "gta6": "GTA 6"}
# GTA 6: varios al día (scripts/gta6.py). 6 es lo que deja subir la cuota gratuita de la API de YouTube (10.000
# unidades al día; cada subida gasta 1.600).
GTA_AL_DIA = int(os.getenv("GTA6_AL_DIA") or 6)
FRANJAS_GTA = ("10:30", "13:00", "15:00", "17:30", "19:30", "21:30")  # el público de juegos, sobre todo por la tarde
GTA_TIPOS = {f"gta6_{i}": f"GTA 6 ({i})" for i in range(1, GTA_AL_DIA + 1)}
QUIZ_AL_DIA = int(os.getenv("GTA6_QUIZ_AL_DIA") or 3)  # quiz de GTA 6 (scripts/gta6_quiz.py) cuando no quedan temas
NOMBRES = {**TIPOS, "actualidad": "Actualidad", "actualidad_2": "Actualidad (tarde)", **GTA_TIPOS}
ACTUALIDAD_AL_DIA = 2
INTENTOS_NOTICIAS = 4  # noticias que se intentan al día como mucho (las que no pasan la verificación no cuentan)
SEGUNDA_NOTICIA_DESDE = 16  # hora: la segunda noticia del día se hace por la tarde, para que sea de lo último

# Las mejores horas para publicar Shorts con público de España (hora peninsular): al despertar y en el transporte,
# a la hora de comer, a la salida del trabajo o de clase y en el pico de la noche. Son reglas generales: con más
# datos del canal conviene ajustarlas con YouTube Studio → «Cuándo están conectados tus espectadores».
FRANJAS = ("08:30", "14:00", "17:30", "19:30", "21:30")
# La franja de cada vídeo: la efeméride, temprano («tal día como hoy» vale todo el día); la noticia de la mañana, a
# la hora de comer; el acertijo, por la tarde (se comenta con calma); el fútbol, antes de los partidos de la noche;
# la segunda noticia, en el pico de la noche.
FRANJA_DE = {"efemeride": "08:30", "actualidad": "14:00", "acertijo": "17:30", "futbol": "19:30", "actualidad_2": "21:30",
             **{t: FRANJAS_GTA[min(i, len(FRANJAS_GTA) - 1)] for i, t in enumerate(GTA_TIPOS)}}
MARGEN_MIN = 20       # una franja a menos de esto ya no da tiempo: se pasa a la siguiente
SEPARACION_MIN = 45   # dos vídeos no salen más juntos que esto
# Por adelantado: la efeméride y el acertijo no dependen de lo que pase hoy, así que el piloto los deja hechos y
# programados en YouTube para los próximos días. Si el ordenador se queda apagado, el canal sigue publicando.
# Se usan las subidas que sobran de la cuota del día (cada día caben 6; se hacen 5), así que el colchón se llena
# poco a poco: uno más cada día hasta tener ADELANTO_DIAS días.
ADELANTABLES = ("efemeride", "acertijo")
ADELANTO_DIAS = int(os.getenv("PILOTO_ADELANTO_DIAS") or 3)
# Un vídeo largo a la semana: las horas de vídeos largos son la única vía real a la monetización (las de los Shorts
# no cuentan). El piloto escribe el guion el lunes y te avisa; tú lo revisas en «Vídeos largos» (la IA se equivoca
# en los datos históricos: sin revisión no se sube) y desde allí se dibuja, se monta y se sube.
# Temas de historia de España y del mundo que se buscan mucho (títulos de artículos de Wikipedia en español).
TEMAS_LARGOS = [
    "Golpe de Estado en España de 1981", "Transición española", "Grande y Felicísima Armada",
    "Atentados del 11 de marzo de 2004", "Al-Ándalus", "Guerra de la Independencia española", "Desastre del 98",
    "Conquista de México", "Reyes Católicos", "Expedición de Magallanes-Elcano", "Franquismo",
    "Hundimiento del RMS Titanic", "Accidente de Chernóbil", "Caída del muro de Berlín", "Felipe II de España",
    "Guerra de sucesión española", "Hispania", "Copa Mundial de Fútbol de 2010",
]

CONFIG_INICIAL = {
    "activo": False,
    "efemeride": True, "acertijo": True, "futbol": True, "actualidad": True, "gta6": False,
    # Cuándo trabaja, además de al encender el ordenador: un rato antes de cada franja de publicación
    "revisiones": ["07:45", "12:45", "16:30", "20:15"],
}
BUSQUEDAS_FUTBOL = ["LaLiga", "Real Madrid", "FC Barcelona", "selección española fútbol", "Champions League",
                    "fichajes fútbol", "Atlético de Madrid"]
# Titulares que no son una noticia: previas, horarios, dónde verlo, rumores, quinielas, opinión.
NO_ES_NOTICIA = re.compile(
    r"horario|d[oó]nde ver|a qu[eé] hora|en directo|previa|alineaci[oó]n(?:es)? probable|posible once|pron[oó]stico|"
    r"apuesta|quiniela|rumor|podr[ií]a|estar[ií]a|interesa|suena para|sigue en vivo|minuto a minuto|c[oó]mo queda|"
    r"opini[oó]n|\bvs\.?\b|claves del|se enfrentan?|se enfrentar[aá]n?|se miden|se medir[aá]n?|esta noche|"
    r"se jugar[aá]|se disputar[aá]|buscar[aá]n?|recibe a|visita a|antes del partido|convocatoria|en juego", re.I)
# El canal solo cuenta fútbol masculino: fuera titulares, artículos y guiones de fútbol femenino.
FUTBOL_FEMENINO = re.compile(
    r"femenin[oa]s?|\bliga f\b|\bfemen[ií]\b|\bwomen|\bwsl\b|nwsl|primera iberdrola|uwcl|jugadoras|futbolistas? "
    r"espa[nñ]olas|las chicas|campeonas|internacionales espa[nñ]olas|alexia|putellas|aitana|bonmat[ií]|paralluelo|"
    r"jenni hermoso|montse tom[eé]|olga carmona|cata coll|irene paredes|mariona|esther gonz[aá]lez|la roja femenina",
    re.I)
# Si a las 16:00 no hay ninguna noticia de fútbol que valga, el vídeo de las 19:30 cuenta un momento histórico del
# fútbol masculino (artículos de Wikipedia en español comprobados).
HORA_FUTBOL_HISTORICO = 16
TEMAS_FUTBOL_HISTORICO = [
    "Copa Mundial de Fútbol de 2010", "Eurocopa 2012", "Eurocopa 2024", "Liga de Campeones de la UEFA 2013-14",
    "Final de la Liga de Campeones de la UEFA 2008-09", "Liga de Campeones de la UEFA 1999-2000", "Eurocopa 2004",
    "Copa Mundial de Fútbol de 1930", "Copa Mundial de Fútbol de 1950", "Copa Mundial de Fútbol de 1970",
    "Copa Mundial de Fútbol de 1982", "Copa Mundial de Fútbol de 1986", "Copa Mundial de Fútbol de 2022",
    "Alfredo Di Stéfano", "Ladislao Kubala", "Johan Cruyff", "Diego Armando Maradona", "Pelé",
    "Luis Suárez Miramontes", "Telmo Zarra", "Raúl González Blanco", "Andrés Iniesta", "Xavi Hernández",
    "Iker Casillas", "Fernando Torres", "David Villa", "Paolo Maldini", "Zinedine Zidane", "Lionel Messi",
    "Cristiano Ronaldo", "Luis Aragonés", "Vicente del Bosque", "Ronaldinho", "Hugo Sánchez", "Emilio Butragueño",
    "Paolo Rossi", "Franz Beckenbauer", "Leicester City Football Club"]
USADOS_FUTBOL_HISTORICO = RAIZ / "salida" / "_trabajo" / "futbol_historico_usados.json"
# Un guion que, aun partiendo de un resultado, se ha escrito como previa («se enfrentan esta noche», «se jugará a
# las 21:00»): pasa cuando entre los artículos se cuela una previa del mismo partido. Se mira el título y la voz.
GUION_PREVIA = re.compile(
    r"se enfrentan|se enfrentar[aá]n?|se miden|se medir[aá]n?|esta noche|ma[nñ]ana se|se jugar[aá]|se juega el|"
    r"se disputar[aá]|arranca a las|empieza a las|a las \d{1,2}[:.]\d{2}|se transmite|d[oó]nde ver|en directo|"
    r"buscar[aá]n? (?:la|el|su)|intentar[aá]n?", re.I)
PROMPT_PASADO = """Te paso el guion de un Short de fútbol que se publica HOY ({hoy}). ¿Cuenta un hecho que YA HA PASADO
(un resultado, un fichaje oficial, una sanción, un récord)? Es "previa" si habla de un partido que aún no se ha jugado,
da horarios o dónde verlo, o usa el futuro para lo principal. Responde SOLO con JSON: {{"pasado": true|false,
"motivo": "una frase"}}"""
PROMPT_FUTBOL = """Eres el editor de un canal español de Shorts de fútbol. De los TITULARES de hoy elige hasta 3
noticias de fútbol para un vídeo de 40 segundos, la mejor primero: resultados y goles importantes, fichajes
confirmados, récords, lesiones de estrellas, polémicas arbitrales, la selección.
NUNCA fútbol femenino (Liga F, selección femenina, jugadoras): el canal solo cuenta fútbol masculino.
SOLO cosas que YA HAN PASADO y que cuentan varios medios como un hecho (un partido ya jugado, un fichaje ya oficial,
una sanción ya impuesta). NUNCA previas de partidos que aún no se han jugado, horarios, dónde verlo, rumores de
fichajes, quinielas ni opiniones. Si no hay ninguna que valga, devuelve la lista vacía. No repitas lo YA CONTADO.
Responde SOLO con JSON: {"candidatas": [{"titular": "…", "busqueda": "3-6 palabras para buscarla en la prensa",
"motivo": "por qué engancha"}]}"""


def configuracion() -> dict:
    return {**CONFIG_INICIAL, **pa.leer_json(CONFIG, {})}


def guardar_configuracion(cambios: dict) -> dict:
    config = {**configuracion(), **cambios}
    pa.escribir_json(CONFIG, config)
    return config


def hechos_hoy() -> dict:
    """{tipo: nombre del guion} de lo que el piloto ya ha hecho hoy."""
    return pa.leer_json(ESTADO, {}).get(date.today().isoformat(), {})


def apuntar(tipo: str, nombre: str) -> None:
    estado = pa.leer_json(ESTADO, {})
    estado = {dia: v for dia, v in estado.items() if dia >= str(date.today().replace(day=1))}  # solo este mes
    estado.setdefault(date.today().isoformat(), {})[tipo] = nombre
    pa.escribir_json(ESTADO, estado)


def registrar(texto: str) -> None:
    pa.registrar(texto)


# --- Hacer un vídeo ---------------------------------------------------------------------------------

def _guiones_nuevos(desde: float) -> list:
    return sorted((r for r in paso3_video.CARPETA_GUIONES.glob("*.json") if r.stat().st_mtime >= desde),
                  key=lambda r: r.stat().st_mtime)


def montar(ruta: Path) -> bool:
    """Voz y vídeo de un guion."""
    if pa.ejecutar("paso2_audio.py", str(ruta)) == 1:
        return False
    return pa.ejecutar("paso3_video.py", str(paso3_video.CARPETA_AUDIO / ruta.stem), "--forzar") == 0


def mejor_hora(tipo: str, ahora: datetime = None):
    """La hora de hoy a la que debe salir un vídeo de ese tipo: su franja; si ya ha pasado o está ocupada, la
    siguiente franja buena libre; None si hoy ya no queda ninguna (entonces se publica al momento)."""
    import programados
    ahora = ahora or datetime.now()
    hoy = ahora.date()
    ocupadas = []
    for video in programados.leer()["videos"]:
        try:
            hora = datetime.strptime(video["hora"][:16], programados.FORMATO)
        except (KeyError, ValueError):
            continue
        if hora.date() == hoy:
            ocupadas.append(hora)
    franjas = [datetime.combine(hoy, datetime.strptime(f, "%H:%M").time())
               for f in (FRANJAS_GTA if tipo.startswith("gta6") else FRANJAS)]
    propia = datetime.combine(hoy, datetime.strptime(FRANJA_DE.get(tipo, FRANJAS[0]), "%H:%M").time())
    # Primero la suya; después, las siguientes del día (y, si no, las anteriores que aún no hayan pasado)
    orden = [propia] + [f for f in franjas if f > propia] + [f for f in franjas if f < propia]
    for franja in orden:
        libre = all(abs((franja - o).total_seconds()) >= SEPARACION_MIN * 60 for o in ocupadas)
        if libre and (franja - ahora).total_seconds() >= MARGEN_MIN * 60:
            return franja
    return None


def publicar(tipo: str, ruta: Path, config: dict = None) -> bool:
    """Lo programa en YouTube a su mejor hora de hoy (o lo publica ya si no queda ninguna). False si tiene dudas."""
    import programados
    guion = json.loads(ruta.read_text(encoding="utf-8"))
    if guion.get("sin_respaldo"):
        return False
    guion["verificado"], guion["verificado_automatico"] = True, True
    ruta.write_text(json.dumps(guion, ensure_ascii=False, indent=2), encoding="utf-8")
    cuando = mejor_hora(tipo)
    try:
        programados.anadir(ruta.stem, (cuando or datetime.now()).strftime(programados.FORMATO))
        if not cuando:
            programados.publicar_ya(ruta.stem)
        programados.revisar()  # lo sube ya a YouTube, programado: sale a su hora aunque se apague el ordenador
    except Exception as error:  # noqa: BLE001 — el vídeo está hecho: se publica a mano desde el menú
        registrar(f"No se pudo programar «{guion.get('titulo')}»: {error}")
        avisos.notificar(f"{canal.NOMBRE} · no se pudo publicar", f"«{guion.get('titulo')}» está hecho; publícalo desde Mis vídeos.")
        return True
    registrar(f"✔ {NOMBRES.get(tipo, tipo)}: «{guion.get('titulo')}» → "
              + (f"programado para las {cuando:%H:%M}" if cuando else "ya no quedan franjas hoy: se publica ahora"))
    return True


def tipo_del_guion(guion: dict) -> str:
    if guion.get("acertijo"):
        return "acertijo"
    if guion.get("futbol"):
        return "futbol"
    if guion.get("actualidad"):
        return "actualidad"
    if guion.get("anio_evento"):
        return "efemeride"
    return ""


def en_cola(tipo: str, dia: date) -> str:
    """El vídeo de ese tipo que ya está en la cola (o en YouTube) para salir ese día; "" si no hay."""
    import programados
    for video in programados.leer()["videos"]:
        if video.get("hora", "")[:10] != dia.isoformat() or video.get("estado") == "error":
            continue
        guion = pa.leer_json(paso3_video.CARPETA_GUIONES / f"{video['nombre']}.json", {})
        if tipo_del_guion(guion) == tipo and not guion.get("descartado"):
            return video["nombre"]
    return ""


def _hacer(tipo: str, config: dict, crear_guion, intentos: int = 2) -> bool:
    """Crea el guion con `crear_guion()` (devuelve su ruta o None), lo monta y lo publica. Con dudas, otro intento."""
    for intento in range(intentos):
        ruta = crear_guion()
        if not ruta:
            return False
        # Los de GTA 6 ya salen montados de gta6.py (sus planos dependen de la duración de la voz)
        if not tipo.startswith("gta6") and not montar(ruta):
            avisos.notificar(f"{canal.NOMBRE} · piloto automático",
                             f"No se pudo montar el vídeo de {NOMBRES.get(tipo, tipo).lower()}.")
            return False
        apuntar(tipo, ruta.stem)
        if publicar(tipo, ruta, config):
            return True
        guion = json.loads(ruta.read_text(encoding="utf-8"))
        registrar(f"«{guion.get('titulo')}» tiene {len(guion['sin_respaldo'])} frase(s) sin respaldo: no se publica solo."
                  + (" Pruebo con otro tema." if intento + 1 < intentos else ""))
    avisos.notificar(f"{canal.NOMBRE} · revisa un vídeo",
                     f"El de {NOMBRES.get(tipo, tipo).lower()} de hoy tiene frases dudosas: está en Mis vídeos esperando "
                     "tu revisión.")
    return False


def _guion_efemeride():
    inicio = time.time() - 1
    # --fecha-confirmada: solo hechos cuyo artículo dice que pasaron tal día como hoy (la lista de Wikipedia falla)
    pa.ejecutar("paso1_guiones.py", "--fecha", date.today().isoformat(), "--cantidad", "1", "--sin-repetir",
                "--fecha-confirmada", "--idiomas", "es")
    nuevos = _guiones_nuevos(inicio)
    return nuevos[-1] if nuevos else None


def _guion_acertijo():
    inicio = time.time() - 1
    pa.ejecutar("acertijos.py", "--cantidad", "1")
    nuevos = _guiones_nuevos(inicio)
    return nuevos[-1] if nuevos else None


def _futbol_contado(dias: int = 4) -> list:
    limite = date.fromordinal(date.today().toordinal() - dias).isoformat()
    titulos = []
    for ruta in paso3_video.CARPETA_GUIONES.glob("*_actualidad_*.json"):
        guion = pa.leer_json(ruta, {})
        if guion.get("futbol") and guion.get("fecha", "") >= limite:
            titulos.append(guion.get("titulo", ""))
    return titulos


def _guion_futbol():
    import actualidad
    import paso1_guiones
    import radar
    titulares = [(medio, titular) for medio, titular in radar.titulares_bing(BUSQUEDAS_FUTBOL)
                 if not NO_ES_NOTICIA.search(titular) and not FUTBOL_FEMENINO.search(titular)]
    if not titulares:
        registrar("Fútbol: no hay titulares ahora.")
        return _futbol_historico_si_toca()
    datos = "TITULARES:\n" + "\n".join(f"- {medio}: {titular}" for medio, titular in titulares[:80])
    datos += "\n\nYA CONTADO:\n" + ("\n".join(f"- {t}" for t in _futbol_contado()) or "- (nada)")
    try:
        candidatas = json.loads(paso1_guiones.llamar_groq(
            os.getenv("GROQ_API_KEY", ""), os.getenv("MODELO") or paso1_guiones.MODELO_POR_DEFECTO, PROMPT_FUTBOL,
            datos)).get("candidatas", [])
    except (ValueError, AttributeError):
        candidatas = []
    for candidata in candidatas[:3]:
        if (not isinstance(candidata, dict) or not candidata.get("busqueda")
                or NO_ES_NOTICIA.search(str(candidata.get("titular", "")))
                or FUTBOL_FEMENINO.search(f"{candidata.get('titular', '')} {candidata.get('busqueda', '')}")):
            continue
        registrar(f"Fútbol, candidata: {candidata.get('titular')}")
        busqueda = actualidad.buscar(str(candidata["busqueda"]), dias=2)
        # Fuera las previas del mismo partido: si se cuelan, el guion acaba contando el partido como si fuera hoy
        reconocidos = [i for i, a in enumerate(busqueda["articulos"])
                       if a["reconocido"] and not NO_ES_NOTICIA.search(a.get("titulo", ""))
                       and not FUTBOL_FEMENINO.search(a.get("titulo", ""))]
        if len({busqueda["articulos"][i]["medio"] for i in reconocidos}) < 2:
            registrar("    descartada: la cuentan menos de 2 medios reconocidos")
            continue
        inicio = time.time() - 1
        pa.ejecutar("paso1_guiones.py", "--actualidad", busqueda["id"], "--articulos",
                    ",".join(map(str, reconocidos[:5])), "--idiomas", "es")
        nuevos = _guiones_nuevos(inicio)
        if nuevos:
            guion = json.loads(nuevos[-1].read_text(encoding="utf-8"))
            texto = " ".join([guion.get("titulo", "")] + [e.get("narracion", "") for e in guion.get("escenas", [])])
            motivo = "es de fútbol femenino" if FUTBOL_FEMENINO.search(texto) else _es_previa(guion)
            if motivo:
                registrar(f"    descartada: el guion «{guion.get('titulo')}» no vale ({motivo})")
                guion["descartado"] = True
                nuevos[-1].write_text(json.dumps(guion, ensure_ascii=False, indent=2), encoding="utf-8")
                continue
            # Su estilo (dibujos, o fotos y dibujos) se elige en Ajustes → Estilo de los Shorts
            guion.update(futbol=True, personaje="futbolista")
            if "#futbol" not in [h.lower() for h in guion.get("hashtags", [])]:
                guion["hashtags"] = ["#futbol", *guion.get("hashtags", [])][:5]
            nuevos[-1].write_text(json.dumps(guion, ensure_ascii=False, indent=2), encoding="utf-8")
            return nuevos[-1]
    registrar("Fútbol: ninguna noticia con medios suficientes ahora.")
    return _futbol_historico_si_toca()


def _futbol_historico_si_toca():
    """Sin noticia: hasta las 16:00 se espera a la próxima revisión; después, un momento histórico del fútbol."""
    if datetime.now().hour < HORA_FUTBOL_HISTORICO:
        registrar("    se vuelve a mirar en la próxima revisión.")
        return None
    usados = pa.leer_json(USADOS_FUTBOL_HISTORICO, [])
    libres = [t for t in TEMAS_FUTBOL_HISTORICO if t not in usados] or TEMAS_FUTBOL_HISTORICO
    for tema in libres[:2]:
        registrar(f"Fútbol: sin noticia que valga; toca historia: «{tema}»")
        usados = [t for t in usados if t != tema] + [tema]
        pa.escribir_json(USADOS_FUTBOL_HISTORICO, usados)
        inicio = time.time() - 1
        pa.ejecutar("paso1_guiones.py", "--tema", tema, "--idiomas", "es", "--indicaciones",
                    "Short de fútbol histórico: cuenta el momento clave con el resultado, los nombres y las fechas "
                    "exactas del artículo, como una historia con tensión hasta el final.")
        nuevos = _guiones_nuevos(inicio)
        if nuevos:
            guion = json.loads(nuevos[-1].read_text(encoding="utf-8"))
            guion.update(futbol=True, futbol_historico=True, personaje="futbolista")
            guion["hashtags"] = list(dict.fromkeys(["#futbol", "#historia", *guion.get("hashtags", [])]))[:5]
            nuevos[-1].write_text(json.dumps(guion, ensure_ascii=False, indent=2), encoding="utf-8")
            return nuevos[-1]
    return None


def _es_previa(guion: dict) -> str:
    """Por qué el guion de fútbol es una previa y no una noticia ya pasada ("" si está bien)."""
    import paso1_guiones
    texto = " ".join([guion.get("titulo", "")] + [e.get("narracion", "") for e in guion.get("escenas", [])])
    encontrado = GUION_PREVIA.search(texto)
    if encontrado:
        return f"dice «{encontrado.group(0)}»"
    try:
        juicio = json.loads(paso1_guiones.llamar_groq(
            os.getenv("GROQ_API_KEY", ""), os.getenv("MODELO") or paso1_guiones.MODELO_POR_DEFECTO,
            PROMPT_PASADO.format(hoy=date.today().isoformat()), texto))
    except (ValueError, AttributeError):
        return ""  # sin juez, vale lo que ya han filtrado las reglas
    return "" if juicio.get("pasado") is not False else str(juicio.get("motivo") or "la IA lo ve como previa")


def _gta6_listo():
    """Un vídeo de GTA 6 ya hecho de antemano (desde el menú o a mano) que aún no se ha publicado ni descartado."""
    estado = pa.leer_json(ESTADO, {})
    del_piloto = {n for dia in estado.values() if isinstance(dia, dict) for n in dia.values()}
    for ruta in sorted(paso3_video.CARPETA_GUIONES.glob("*_gta6_*.json"), key=lambda r: r.stat().st_mtime):
        guion = pa.leer_json(ruta, {})
        if (ruta.stem not in del_piloto and guion.get("video") and Path(guion["video"]).exists()
                and not guion.get("youtube") and not guion.get("descartado") and not guion.get("sin_respaldo")):
            return ruta
    return None


def _guion_gta6():
    """El siguiente vídeo de GTA 6: uno ya hecho que esté esperando o, si no, el del siguiente tema (ya montado).
    None si no quedan temas o falla."""
    listo = _gta6_listo()
    if listo:
        registrar(f"GTA 6: publico uno que ya estaba hecho ({listo.stem}).")
        return listo
    inicio = time.time() - 1
    pa.ejecutar("gta6.py", "--siguiente")
    # Solo vale si tiene vídeo: si falló algo (la voz sin internet, el montaje…) el guion existe pero no se publica
    nuevos = [r for r in _guiones_nuevos(inicio) if "_gta6_" in r.name
              and Path(pa.leer_json(r, {}).get("video") or "-").exists()]
    if not nuevos:
        # Sin temas nuevos: un quiz de 3 preguntas con el mismo material oficial. Como mucho QUIZ_AL_DIA, para que
        # las preguntas duren y el canal no sea solo quiz.
        de_hoy = list(paso3_video.CARPETA_GUIONES.glob(f"{date.today().isoformat()}_gta6_quiz*.json"))
        if len(de_hoy) >= QUIZ_AL_DIA:
            registrar(f"GTA 6: no quedan temas nuevos y ya hay {len(de_hoy)} quiz hoy; nada más por hoy.")
            return None
        registrar("GTA 6: no quedan temas nuevos; hago un quiz con el material oficial.")
        inicio = time.time() - 1
        pa.ejecutar("gta6_quiz.py")
        nuevos = [r for r in _guiones_nuevos(inicio) if "_gta6_quiz" in r.name
                  and Path(pa.leer_json(r, {}).get("video") or "-").exists()]
        if not nuevos:
            registrar("GTA 6: el quiz ha fallado; mira el registro.")
    return nuevos[-1] if nuevos else None


CREADORES = {"efemeride": _guion_efemeride, "acertijo": _guion_acertijo, "futbol": _guion_futbol}


# --- El día --------------------------------------------------------------------------------------------

def _esperar_internet(minutos: int = 5) -> bool:
    """Al encender, la wifi tarda: espera a que haya conexión."""
    for _ in range(minutos * 6):
        try:
            socket.create_connection(("api.groq.com", 443), timeout=5).close()
            return True
        except OSError:
            time.sleep(10)
    return False


def _es_mi_turno() -> bool:
    """Solo un piloto a la vez (el del arranque y el de la tarea diaria pueden coincidir)."""
    try:
        if CERROJO.exists() and time.time() - CERROJO.stat().st_mtime < 3 * 3600:
            return False
        CERROJO.parent.mkdir(parents=True, exist_ok=True)
        CERROJO.write_text(str(os.getpid()))
        return True
    except OSError:
        return True


def trabajar(config: dict, solo: str = "") -> None:
    if hasattr(ctypes, "windll"):  # que el ordenador no se suspenda mientras trabaja
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
    if not _esperar_internet():
        registrar("Piloto automático: no hay internet; lo intento en la próxima revisión.")
        return
    registrar("=== Piloto automático: los vídeos de hoy ===")
    if config.get("gta6") and solo in ("", "gta6"):
        _gta6_del_dia(config)
    for tipo in CREADORES:
        if (solo and tipo != solo) or not config.get(tipo):
            continue
        if tipo in hechos_hoy() and not solo:
            registrar(f"{TIPOS[tipo]}: ya está hecho hoy.")
            continue
        if tipo in ADELANTABLES and en_cola(tipo, date.today()):
            apuntar(tipo, en_cola(tipo, date.today()))
            registrar(f"{TIPOS[tipo]}: el de hoy ya estaba hecho por adelantado.")
            continue
        try:
            # Con frases dudosas se prueba con otro tema (el acertijo no tiene datos que verificar)
            _hacer(tipo, config, CREADORES[tipo], intentos={"efemeride": 3, "futbol": 2}.get(tipo, 1))
        except Exception:  # un fallo en uno no para los demás
            registrar(f"Error con {TIPOS[tipo].lower()}:\n" + traceback.format_exc())
    if config.get("actualidad") and not solo:
        try:
            _actualidad()
        except Exception:
            registrar("Error con la actualidad:\n" + traceback.format_exc())
    if not solo:
        try:
            _adelantar(config)
        except Exception:
            registrar("Error al adelantar vídeos:\n" + traceback.format_exc())
        _liberar_espacio(config)
        try:
            _largo_semanal(config)
        except Exception:
            registrar("Error con el vídeo largo de la semana:\n" + traceback.format_exc())
    registrar("=== Piloto automático: hecho por ahora ===")


def _subidas_pendientes_hoy(config: dict) -> int:
    """Las subidas que aún le faltan hoy al piloto (lo que no se puede adelantar: noticias y fútbol)."""
    faltan = 0
    if config.get("actualidad"):
        faltan += max(0, ACTUALIDAD_AL_DIA - len([n for n in noticias_hoy() if n.get("publicado")]))
    if config.get("futbol") and "futbol" not in hechos_hoy():
        faltan += 1
    return faltan


def _adelantar(config: dict) -> None:
    """Deja hechos y programados la efeméride y el acertijo de los próximos días, con las subidas que sobran hoy.
    Uno por pasada y solo si, contando lo que falta de hoy, aún cabe en la cuota de YouTube."""
    import programados
    from datetime import timedelta
    if ADELANTO_DIAS <= 0:
        return
    huecos = [(dia, tipo) for n in range(1, ADELANTO_DIAS + 1)
              for dia in [date.today() + timedelta(days=n)]
              for tipo in ADELANTABLES if config.get(tipo) and not en_cola(tipo, dia)]
    if not huecos:
        registrar(f"Por adelantado: ya están los de los próximos {ADELANTO_DIAS} días.")
        return
    libres = programados.MAX_SUBIDAS_DIA - programados.subidas_ultimas_24h() - _subidas_pendientes_hoy(config)
    if libres <= 0:
        registrar(f"Por adelantado: hoy no sobra cuota de YouTube (faltan {len(huecos)} por hacer); otro día.")
        return
    dia, tipo = huecos[0]
    registrar(f"Por adelantado: {TIPOS[tipo].lower()} del {dia:%d-%m}.")
    for _ in range({"efemeride": 3}.get(tipo, 1)):
        inicio = time.time() - 1
        if tipo == "efemeride":
            pa.ejecutar("paso1_guiones.py", "--fecha", dia.isoformat(), "--cantidad", "1", "--sin-repetir",
                        "--fecha-confirmada", "--idiomas", "es")
        else:
            pa.ejecutar("acertijos.py", "--cantidad", "1")
        nuevos = _guiones_nuevos(inicio)
        if not nuevos or not montar(nuevos[-1]):
            registrar("    no se pudo hacer; se vuelve a probar en la próxima pasada.")
            return
        guion = json.loads(nuevos[-1].read_text(encoding="utf-8"))
        if guion.get("sin_respaldo"):
            registrar(f"    «{guion.get('titulo')}» tiene frases sin respaldo: pruebo con otro.")
            guion["descartado"] = True
            pa.escribir_json(nuevos[-1], guion)
            continue
        guion["verificado"], guion["verificado_automatico"] = True, True
        pa.escribir_json(nuevos[-1], guion)
        hora = datetime.combine(dia, datetime.strptime(FRANJA_DE[tipo], "%H:%M").time())
        programados.anadir(nuevos[-1].stem, hora.strftime(programados.FORMATO))
        programados.revisar()
        registrar(f"✔ Por adelantado: «{guion.get('titulo')}» → {hora:%d-%m a las %H:%M}")
        return


def largos_pendientes() -> list:
    """Los vídeos largos que aún no están en YouTube: (carpeta, guion). Son los que esperan tu revisión."""
    pendientes = []
    for guion_json in sorted((RAIZ / "salida" / "largos").glob("*/guion.json")):
        guion = pa.leer_json(guion_json, {})
        if guion and not guion.get("youtube") and not guion.get("descartado"):
            pendientes.append((guion_json.parent, guion))
    return pendientes


def _largo_semanal(config: dict) -> None:
    """Una vez por semana (en la primera pasada del lunes o después): el guion del vídeo largo, listo para revisar.
    Si el de la semana anterior sigue sin revisar, no hace otro: te lo recuerda."""
    if not config.get("largo_semanal", True):
        return
    estado = pa.leer_json(ESTADO, {})
    semana = "{}-S{:02d}".format(*date.today().isocalendar()[:2])
    if estado.get("largo_semana") == semana:
        return
    pendientes = largos_pendientes()
    if pendientes:
        carpeta, guion = pendientes[0]
        registrar(f"Vídeo largo: «{guion.get('titulo') or guion.get('tema')}» sigue esperando tu revisión.")
        avisos.notificar(f"{canal.NOMBRE} · vídeo largo de la semana",
                         f"«{guion.get('titulo') or guion.get('tema')}» espera tu revisión en Vídeos largos. "
                         "Son las horas que cuentan para monetizar.")
    else:
        hechos = {pa.leer_json(g, {}).get("tema") for g in (RAIZ / "salida" / "largos").glob("*/guion.json")}
        for tema in [t for t in TEMAS_LARGOS if t not in hechos][:2]:  # si Wikipedia no da material, el siguiente
            registrar(f"Vídeo largo de la semana: escribo el guion de «{tema}».")
            if pa.ejecutar("video_largo.py", tema, "--solo-guion") == 0:
                avisos.notificar(f"{canal.NOMBRE} · vídeo largo listo para revisar",
                                 f"El guion de «{tema}» está en Vídeos largos. Revísalo (unos 30 min) y dale a "
                                 "hacer el vídeo: son las horas que cuentan para monetizar.")
                break
        else:
            registrar("Vídeo largo: no he podido escribir ningún guion esta semana.")
            return
    estado = pa.leer_json(ESTADO, {})
    estado["largo_semana"] = semana
    pa.escribir_json(ESTADO, estado)


def _gta6_del_dia(config: dict) -> None:
    """Los vídeos de GTA 6 que falten hoy, uno detrás de otro; para en cuanto no quedan temas."""
    ultima = datetime.combine(date.today(), datetime.strptime(FRANJAS_GTA[-1], "%H:%M").time())
    if (ultima - datetime.now()).total_seconds() < MARGEN_MIN * 60:
        # Ya no queda ninguna hora buena hoy: mejor guardarlos para mañana que publicarlos de noche de golpe
        registrar("GTA 6: ya no quedan horas buenas hoy; los vídeos se hacen mañana.")
        return
    if any(t not in hechos_hoy() for t in GTA_TIPOS):
        pa.ejecutar("gta6_trailers.py")  # planos de los tráileres nuevos de salida/gta6/trailers (si hay)
    for tipo in GTA_TIPOS:
        if tipo in hechos_hoy():
            continue
        try:
            if not _hacer(tipo, config, _guion_gta6, intentos=1) and tipo not in hechos_hoy():
                return  # sin temas o con un fallo: no tiene sentido seguir hoy
        except Exception:
            registrar(f"Error con {NOMBRES[tipo]}:\n" + traceback.format_exc())
            return


def _liberar_espacio(config: dict) -> None:
    """Una vez al día: borra del ordenador lo de los vídeos publicados hace más de «limpieza_dias» (ver limpieza.py)."""
    dias = int(config.get("limpieza_dias", 7) or 0)
    estado = pa.leer_json(ESTADO, {})
    if dias <= 0 or estado.get("limpieza") == date.today().isoformat():
        return
    try:
        import limpieza
        r = limpieza.limpiar(dias)
        if r["archivos"]:
            registrar(f"Espacio liberado: {r['megas']} MB ({r['videos']} vídeos publicados hace más de {dias} días; "
                      "siguen en YouTube).")
    except Exception:
        registrar("Error al liberar espacio:\n" + traceback.format_exc())
    estado = pa.leer_json(ESTADO, {})
    estado["limpieza"] = date.today().isoformat()
    pa.escribir_json(ESTADO, estado)


def noticias_hoy() -> list:
    """Las noticias que el piloto ha convertido en vídeo hoy."""
    hoy = date.today().isoformat()
    return [c for c in pa.contados(0) if c["fecha"] == hoy]


def _actualidad() -> None:
    """La noticia que toque ahora: la primera del día, a cualquier hora; la segunda, por la tarde."""
    # Cuentan las que han salido: una noticia que se quedó en «revísalo» no ocupa su hueco, se prueba con otra
    # (como mucho INTENTOS_NOTICIAS al día, para no gastar el cupo de la IA en un mal día).
    intentos = noticias_hoy()
    hechas = len([n for n in intentos if n.get("publicado")])
    if hechas >= ACTUALIDAD_AL_DIA:
        registrar("Actualidad: ya están las dos noticias de hoy.")
        return
    if len(intentos) >= INTENTOS_NOTICIAS:
        registrar(f"Actualidad: ya se han intentado {len(intentos)} noticias hoy; no se prueban más.")
        return
    if hechas == 1 and datetime.now().hour < SEGUNDA_NOTICIA_DESDE:
        registrar(f"Actualidad: la segunda noticia se hace a partir de las {SEGUNDA_NOTICIA_DESDE}:00.")
        return
    tipo = "actualidad" if hechas == 0 and datetime.now().hour < SEGUNDA_NOTICIA_DESDE else "actualidad_2"
    pa.crear_video({**pa.configuracion(), "max_dia": INTENTOS_NOTICIAS},
                   publicar_con=lambda nombre, ruta, guion: _publicar_noticia(tipo, ruta, guion))


def _publicar_noticia(tipo: str, ruta: Path, guion: dict) -> bool:
    if publicar(tipo, ruta):
        return True
    registrar(f"NO se publica «{guion.get('titulo')}»: el verificador marcó {len(guion.get('sin_respaldo', []))} frase(s).")
    avisos.notificar(f"{canal.NOMBRE} · revisa la noticia de hoy",
                     f"«{guion.get('titulo')}» tiene frases dudosas: está en Mis vídeos esperando tu revisión.")
    return False


def noticia_publicada(nombre: str) -> None:
    """Apunta que una noticia que estaba esperando revisión ya ha salido (la has aprobado tú)."""
    estado = pa.leer_json(pa.ESTADO, {})
    for contado in estado.get("contados", []):
        if contado.get("nombre") == nombre:
            contado["publicado"] = True
    pa.escribir_json(pa.ESTADO, estado)


def descartar(nombre: str) -> None:
    """Quita de «hoy» un vídeo que no quieres: el piloto podrá hacer otro en su lugar en la próxima revisión."""
    ruta = paso3_video.CARPETA_GUIONES / f"{nombre}.json"
    guion = pa.leer_json(ruta, {})
    if guion:
        guion["descartado"] = True
        pa.escribir_json(ruta, guion)
    estado = pa.leer_json(ESTADO, {})
    hoy = estado.get(date.today().isoformat(), {})
    for tipo in [t for t, n in hoy.items() if n == nombre]:
        del hoy[tipo]
    pa.escribir_json(ESTADO, estado)


def resumen_hoy() -> list:
    """Para el panel: los 5 vídeos de hoy con su estado ({tipo, nombre, titulo, estado, hora, url})."""
    import programados
    config, hechos = configuracion(), hechos_hoy()
    cola = {v["nombre"]: v for v in programados.leer()["videos"]}
    def vale(nombre) -> bool:  # ni descartado ni borrado desde la app
        guion = pa.leer_json(paso3_video.CARPETA_GUIONES / f"{nombre}.json", None)
        return bool(guion) and not guion.get("descartado")

    noticias = sorted((n for n in noticias_hoy() if vale(n["nombre"])),
                      key=lambda n: not n.get("publicado"))  # las que han salido, primero
    tipos = [t for t in CREADORES if config.get(t)] + (list(GTA_TIPOS) if config.get("gta6") else [])
    filas = [(t, hechos.get(t) if hechos.get(t) and vale(hechos[t]) else None) for t in tipos]
    if config.get("actualidad"):
        filas += [(f"actualidad{'_2' if i else ''}", noticias[i]["nombre"] if i < len(noticias) else None)
                  for i in range(ACTUALIDAD_AL_DIA)]
    resumen = []
    for tipo, nombre in filas:
        fila = {"tipo": tipo, "que": NOMBRES[tipo], "nombre": nombre, "franja": FRANJA_DE[tipo], "estado": "pendiente",
                "titulo": "", "hora": "", "url": "", "dudas": []}
        if nombre:
            guion = pa.leer_json(paso3_video.CARPETA_GUIONES / f"{nombre}.json", {})
            video = cola.get(nombre) or {}
            yt = guion.get("youtube") or {}
            fila["titulo"] = guion.get("titulo", nombre)
            fila["hora"] = (video.get("hora") or yt.get("publicar_el") or "")[11:16]
            fila["url"] = yt.get("url", "")
            if guion.get("sin_respaldo") and not yt:
                fila["estado"] = "revisar"
                fila["dudas"] = [{"frase": d.get("frase", ""), "motivo": d.get("motivo", "")}
                                 for d in guion["sin_respaldo"]]
            elif video.get("estado") == "error":
                fila["estado"] = "error"
            elif yt and (not fila["hora"] or fila["hora"] <= datetime.now().strftime("%H:%M")):
                fila["estado"] = "publicado"
            elif video or yt:
                fila["estado"] = "programado"
            else:
                fila["estado"] = "hecho"
        resumen.append(fila)
    return sorted(resumen, key=lambda f: f["hora"] or f["franja"])


# --- Arranque con Windows ------------------------------------------------------------------------------

_ACCESO = r"""
$acceso = (New-Object -ComObject WScript.Shell).CreateShortcut($env:T_LNK)
$acceso.TargetPath = $env:T_EXE
$acceso.Arguments = '"' + $env:T_SCRIPT + '"'
$acceso.WorkingDirectory = $env:T_DIR
$acceso.Description = 'Piloto automatico de MenteInquieta67: hace los videos del dia al encender'
$acceso.Save()
"""


def activar() -> str:
    """Arranque con Windows (acceso en la carpeta Inicio), tarea diaria de repaso y actualidad a 2 al día."""
    config = guardar_configuracion({"activo": True})
    ejecutable = pa.PYTHONW if pa.PYTHONW.exists() else Path(sys.executable)
    comun = {"T_EXE": ejecutable, "T_SCRIPT": Path(__file__).resolve(), "T_DIR": RAIZ}
    errores = []
    resultado = pa._powershell(_ACCESO, T_LNK=ACCESO, **comun)
    if resultado.returncode != 0:
        errores.append(resultado.stderr.strip()[-200:])
    resultado = pa._powershell(pa._REGISTRAR, T_HORAS=",".join(config["revisiones"]), T_NOMBRE=TAREA,
                               T_DESC="Hace y publica los videos del dia de MenteInquieta67.", **comun)
    if resultado.returncode != 0:
        errores.append(resultado.stderr.strip()[-200:])
    pa.desactivar()  # el piloto de actualidad antiguo ya no va por su cuenta: sus noticias las hace este
    return " · ".join(e for e in errores if e)


def desactivar() -> None:
    guardar_configuracion({"activo": False})
    ACCESO.unlink(missing_ok=True)
    pa._powershell(pa._BORRAR, T_NOMBRE=TAREA)


def arranca_con_windows() -> bool:
    return ACCESO.exists()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Piloto automático: los vídeos del día")
    parser.add_argument("orden", nargs="?", choices=("activar", "desactivar"))
    parser.add_argument("--ahora", action="store_true", help="aunque el piloto esté desactivado")
    parser.add_argument("--solo", choices=tuple(TIPOS), default="", help="solo ese vídeo (aunque ya esté hecho hoy)")
    args = parser.parse_args(argv)
    if args.orden == "activar":
        error = activar()
        print(error or "✔ Piloto automático activado: arranca al encender el ordenador")
        return 1 if error else 0
    if args.orden == "desactivar":
        desactivar()
        print("✔ Piloto automático desactivado")
        return 0
    config = configuracion()
    if not config.get("activo") and not (args.ahora or args.solo):
        return 0
    if not _es_mi_turno():
        registrar("Piloto automático: ya hay otro trabajando.")
        return 0
    try:
        trabajar(config, args.solo)
        return 0
    except Exception:
        registrar("Error inesperado del piloto automático:\n" + traceback.format_exc())
        avisos.notificar(f"{canal.NOMBRE} · error del piloto automático", "Mira el registro en Ajustes.")
        return 2
    finally:
        CERROJO.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())
