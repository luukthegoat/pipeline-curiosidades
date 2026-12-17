"""Vídeos de acertijos contados como una historia: el detective cuenta el caso en viñetas, sale una tarjeta con las
pistas y una cuenta atrás de 10 s que pide escribir la respuesta en los comentarios ANTES de verla, y después la
solución. Todo con dibujos (scripts/dibujos_short.py), sin fotos.

La app elige un acertijo DIFÍCIL de su banco (BANCO_DIFICIL: lógica y trampas clásicas en las que casi todos fallan
al principio; los fáciles de antes ya no se usan) y la IA
(Groq) lo cuenta en viñetas; un segundo modelo descarta los que quedan mal contados, y no se repiten
(salida/_trabajo/acertijos.json). Si el banco se agota, la IA propone clásicos por su cuenta. El guion se guarda en
salida/guiones como los demás: después van la voz (paso 2) y el vídeo (paso 3).

Uso:
    python scripts/acertijos.py                # un acertijo nuevo (solo el guion)
    python scripts/acertijos.py --cantidad 3   # tres
"""
import argparse
import json
import os
import random
import sys
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

import paso1_guiones
from acertijos_banco import BANCO_DIFICIL

load_dotenv()

HECHOS = Path("salida/_trabajo/acertijos.json")
SEGUNDOS = 10  # la cuenta atrás: tiempo para pensar y escribir la respuesta en los comentarios

PROMPT = """Eres guionista de un canal español de Shorts de acertijos que se cuentan como una HISTORIA ilustrada.
Dame {cantidad} acertijo(s) DIFÍCILES: de lógica, de ingenio o con trampa, de los que casi todo el mundo falla al
primer intento (y por eso discute la respuesta en los comentarios). Nada de los facilísimos que ya sabe todo el mundo.

Cada acertijo:
- SOLO acertijos CLÁSICOS y conocidos, de los que llevan años en libros de lógica y concursos (no te inventes
  ninguno: los inventados salen flojos o mal resueltos). Del estilo de: los tres interruptores y la bombilla del
  desván (por el calor) · los dos guardianes, uno que miente y otro que no (preguntar qué diría el otro) · el bate y
  la pelota que cuestan 1,10 (cinco céntimos, no diez) · el caracol en el pozo · las ocho monedas y la balanza.
- Tiene UNA explicación clara y correcta, que encaja con TODO lo que cuenta la historia y hace decir «¡ah, claro!».
- Apto para todos los públicos: nada de suicidios, asesinatos, sangre ni temas ofensivos.
- Se cuenta en 3 o 4 viñetas (la lista "historia" lleva 3 o 4 elementos, uno por viñeta), en presente, con frases fáciles de decir en voz alta. La PRIMERA viñeta empieza
  con lo raro, para enganchar («Este hombre sube diez pisos andando… teniendo ascensor.»).
- La historia cuenta el planteamiento COMPLETO: todos los datos que hacen falta para resolverlo (quien no conozca el
  acertijo tiene que poder deducirlo solo con lo que oye). Entre 40 y 75 palabras en total.
- NADA delata la solución antes de tiempo: ni la narración («se revela…»), ni los rótulos, ni las pistas, ni los
  emojis (si la respuesta es «es su madre», no dibujes una doctora; si es «tenía hipo», no pongas 😮‍💨). Los emojis
  dibujan solo lo que se cuenta: el lugar, los personajes tal como los imagina quien escucha, los objetos.
- Las pistas son HECHOS de la historia que ayudan a pensar («Vive en el piso 20», «Los días de lluvia sube directo»),
  nunca conclusiones ni la respuesta con otras palabras.
- No repitas ninguno de los YA HECHOS ni otro con la misma solución.

Responde SOLO con JSON:
{{"acertijos": [{{
  "titulo": "título del vídeo: una pregunta corta con gancho (máx. 55 caracteres), sin desvelar la solución",
  "historia": [{{"narracion": "lo que dice la voz en esta viñeta (12 a 22 palabras)",
                "iconos": ["1 a 3 emojis que dibujen la viñeta, CADA UNO en su propio elemento: 🏢 🛗 🌧️ ☂️ 🧔 🍺 💧 🚚 👮 …"],
                "texto": "rótulo de la viñeta, 2 a 5 palabras"}}],
  "pistas": ["2 o 3 pistas que resumen lo que se sabe, de 3 a 7 palabras cada una"],
  "pregunta": "la pregunta del acertijo, corta (máx. 8 palabras): «¿Por qué no sube en ascensor?»",
  "solucion": "la respuesta en 1 a 6 palabras",
  "explicacion": "la explicación completa, para decir en voz alta (12 a 30 palabras)",
  "icono": "un emoji de la solución"}}]}}"""


def hechos() -> list:
    try:
        return json.loads(HECHOS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def _del_banco(cantidad: int) -> list:
    """Clásicos ya escritos (acertijos_banco.py) que aún no se han hecho, en orden al azar."""
    hechas = {paso1_guiones.slug(a["solucion"]) for a in hechos()} | {a.get("titulo") for a in hechos()}
    libres = [dict(a, enunciado=" ".join(v["narracion"] for v in a["historia"]), banco=True) for a in BANCO_DIFICIL
              if paso1_guiones.slug(a["solucion"]) not in hechas and a["titulo"] not in hechas]
    random.shuffle(libres)
    return libres[:cantidad]


PROMPT_JUEZ = """Eres un juez exigente de acertijos de ingenio para un canal de vídeos. Para cada acertijo que te paso
(la historia y su solución propuesta), decide:
- "correcta": true solo si la solución explica TODO lo que cuenta la historia, sin contradicciones, y es la clásica.
- "completa": true solo si la historia da TODOS los datos necesarios para deducir la solución.
- "delata": true si la narración, los rótulos, las pistas o los emojis revelan o insinúan la solución antes de tiempo.
- "calidad": de 1 a 5. 5 = acertijo clásico, ingenioso, con un «¡ah, claro!»; 1-2 = flojo, obvio, absurdo, ambiguo o
  que no tiene gracia. Sé duro: ante la duda, baja la nota.
- "dificultad": de 1 a 5. 1 = lo saca casi todo el mundo en un segundo; 3 = hay que pensarlo; 5 = casi nadie lo saca.
Responde SOLO con JSON: {"juicios": [{"n": 1, "correcta": true, "completa": true, "delata": false, "calidad": 4,
"dificultad": 3}]}"""


def _aprobados(api_key: str, candidatos: list) -> list:
    """Los acertijos que un segundo modelo da por correctos y buenos (calidad 4 o 5), los mejores primero."""
    lista = "\n\n".join(
        f"{i}. HISTORIA: {a['enunciado']}\n   RÓTULOS Y EMOJIS: "
        + " | ".join(f"{v['texto']} {' '.join(v['iconos'])}" for v in a["historia"])
        + f"\n   PISTAS: {' | '.join(a['pistas'])}\n   PREGUNTA: {a['pregunta']}\n   SOLUCIÓN: {a['solucion']} "
          f"({a['explicacion']})" for i, a in enumerate(candidatos, 1))
    try:
        juicios = json.loads(paso1_guiones.llamar_groq(
            api_key, os.getenv("MODELO") or paso1_guiones.MODELO_POR_DEFECTO, PROMPT_JUEZ, lista)).get("juicios", [])
    except (ValueError, AttributeError):
        return []
    notas = {int(j["n"]): int(j.get("calidad") or 0) for j in juicios
             if isinstance(j, dict) and j.get("correcta") is True and j.get("completa") is not False
             and j.get("delata") is not True and str(j.get("n", "")).isdigit()
             and int(j.get("dificultad") or 0) >= 3}  # los fáciles no hacen comentar
    buenos = [(notas[i], a) for i, a in enumerate(candidatos, 1) if notas.get(i, 0) >= 4]
    return [a for _, a in sorted(buenos, key=lambda par: -par[0])]


def _lista_de_acertijos(texto: str) -> list:
    """Los acertijos de la respuesta, aunque la IA no respete del todo la forma pedida ({"acertijos": [...]})."""
    try:
        datos = json.loads(texto)
    except ValueError:
        return []
    if isinstance(datos, dict):
        datos = datos.get("acertijos", [datos] if "historia" in datos else [])
    lista = []
    for item in datos if isinstance(datos, list) else []:
        if isinstance(item, dict) and isinstance(item.get("acertijos"), list):
            lista.extend(item["acertijos"])
        elif isinstance(item, dict):
            lista.append(item)
    return lista


def pedir(cantidad: int, intentos: int = 3) -> list:
    """Primero los clásicos ya escritos; cuando se acaban, hasta `intentos` rondas de la IA con su juez."""
    del_banco = _del_banco(cantidad)
    if del_banco:
        return del_banco
    for ronda in range(1, intentos + 1):
        try:
            buenos = _pedir_una_vez(cantidad)
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            print(f"  ronda {ronda}: respuesta de la IA inservible ({error})")
            buenos = []
        if buenos:
            return buenos
        print(f"  ronda {ronda}: ningún acertijo pasó el filtro" + (", se prueba otra vez" if ronda < intentos else ""))
    return []


def _pedir_una_vez(cantidad: int) -> list:
    api_key = os.getenv("GROQ_API_KEY", "")
    if not api_key:
        raise RuntimeError("falta GROQ_API_KEY en el archivo .env")
    ya = "\n".join(f"- {a['enunciado']} → {a['solucion']}" for a in hechos()[-150:]) or "- (ninguno)"
    # Se piden de sobra: un segundo modelo descarta los flojos o mal resueltos.
    texto = paso1_guiones.llamar_groq(api_key, os.getenv("MODELO") or paso1_guiones.MODELO_POR_DEFECTO,
                                      PROMPT.format(cantidad=cantidad + 4), f"YA HECHOS:\n{ya}")
    validos = []
    soluciones = {paso1_guiones.slug(a["solucion"]) for a in hechos()}
    limpio = lambda valor: " ".join(str(valor or "").split())  # noqa: E731
    for a in _lista_de_acertijos(texto):
        if not isinstance(a, dict):
            continue
        historia = [{"narracion": limpio(v.get("narracion")), "iconos": [str(e) for e in v.get("iconos") or []][:3],
                     "texto": limpio(v.get("texto"))[:60]}
                    for v in a.get("historia") or [] if isinstance(v, dict) and limpio(v.get("narracion"))][:5]
        solucion, explicacion = limpio(a.get("solucion")).rstrip("."), limpio(a.get("explicacion"))
        palabras = sum(len(v["narracion"].split()) for v in historia)
        if (len(historia) < 2 or not 30 <= palabras <= 95 or not solucion or not explicacion
                or paso1_guiones.slug(solucion) in soluciones):
            continue
        soluciones.add(paso1_guiones.slug(solucion))
        validos.append({"historia": historia, "enunciado": " ".join(v["narracion"] for v in historia),
                        "pistas": [limpio(p)[:60] for p in a.get("pistas") or [] if limpio(p)][:3],
                        "pregunta": limpio(a.get("pregunta"))[:70] or "¿Cómo es posible?",
                        "solucion": solucion, "explicacion": explicacion, "icono": limpio(a.get("icono")),
                        "titulo": limpio(a.get("titulo"))[:70] or "¿Eres capaz de resolverlo?"})
    return _aprobados(api_key, validos)[:cantidad] if validos else []


# Un Short se decide en los dos primeros segundos: la voz abre con un reto (sin rótulo, que taparía la viñeta),
# y el título lo repite. Van rotando con el número para que no suenen siempre igual.
GANCHOS = ["Casi todo el mundo falla este acertijo.", "Este acertijo engaña a casi todos.",
           "A ver si eres de los pocos que lo sacan.", "Parece fácil. No lo es."]
RETOS_TITULO = ["Casi nadie lo acierta", "Solo los más listos lo sacan", "Parece fácil, pero no",
                "Casi todos fallan"]


def guion_de(acertijo: dict, numero: int) -> dict:
    """El guion del vídeo: las viñetas de la historia, las pistas con la cuenta atrás y la solución."""
    escenas = [{"narracion": v["narracion"], "visual": "story",
                "dibujo": {"tipo": "vineta", "iconos": v["iconos"], "texto": v["texto"]}}
               for v in acertijo["historia"]]
    escenas[0]["narracion"] = f"{GANCHOS[numero % len(GANCHOS)]} {escenas[0]['narracion']}"
    escenas.append({"narracion": f"{acertijo['pregunta']} Escribe tu respuesta en los comentarios antes de ver la "
                                 f"solución. Tienes diez segundos.", "visual": "countdown",
                    "espera_s": SEGUNDOS,
                    "dibujo": {"tipo": "cuenta", "desde": SEGUNDOS, "pregunta": acertijo["pregunta"],
                               "pistas": acertijo["pistas"], "texto": acertijo["enunciado"],
                               "rotulo": "COMENTA ANTES DE VERLA"}})
    escenas.append({"narracion": f"La respuesta: {acertijo['explicacion']} ¿La habías acertado? Dímelo abajo.",
                    "visual": "answer",
                    "dibujo": {"tipo": "solucion", "texto": acertijo["solucion"], "explicacion": "",
                               "icono": acertijo.get("icono", "")}})
    escenas = [{"numero": i, **e} for i, e in enumerate(escenas, start=1)]
    return {
        "fecha": date.today().isoformat(), "anio_evento": None, "evento": f"Acertijo {numero}", "idioma": "es",
        # El número en el título: es una serie, y quien ve uno busca el siguiente
        "titulo": f"{acertijo['titulo'].rstrip()} {RETOS_TITULO[numero % len(RETOS_TITULO)]} | Acertijo n.º {numero}",
        "palabras": paso1_guiones.contar_palabras(escenas),
        "escenas": escenas, "nombre_corto": f"Acertijo {numero}", "gancho": "",  # el gancho taparía la viñeta
        "musica": "misterio",
        "hashtags": ["#acertijo", "#acertijodificil", "#logica", "#reto"],
        "pregunta": "¿Lo has acertado? Di la verdad en los comentarios.",
        "palabras_clave": [], "fuentes": [], "sin_respaldo": [], "verificado": False,
        "acertijo": {"numero": numero, "solucion": acertijo["solucion"]}, "estilo": "dibujos", "personaje": "detective",
    }


def crear(cantidad: int = 1) -> list:
    """Crea los guiones y devuelve sus rutas."""
    rutas = []
    lista = hechos()
    for acertijo in pedir(cantidad):
        numero = len(lista) + 1
        guion = guion_de(acertijo, numero)
        paso1_guiones.CARPETA_SALIDA.mkdir(parents=True, exist_ok=True)
        ruta = paso1_guiones.CARPETA_SALIDA / f"{guion['fecha']}_acertijo_{numero:03d}_es.json"
        ruta.write_text(json.dumps(guion, ensure_ascii=False, indent=2), encoding="utf-8")
        lista.append({"numero": numero, "fecha": guion["fecha"], "enunciado": acertijo["enunciado"],
                      "solucion": acertijo["solucion"], "titulo": acertijo["titulo"]})
        HECHOS.parent.mkdir(parents=True, exist_ok=True)
        HECHOS.write_text(json.dumps(lista, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"  {ruta} · «{acertijo['enunciado']}» → {acertijo['solucion']}")
        rutas.append(ruta)
    return rutas


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Guiones de vídeos de acertijos")
    parser.add_argument("--cantidad", type=int, default=1)
    args = parser.parse_args(argv)
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(errors="replace")
    try:
        rutas = crear(max(1, min(args.cantidad, 5)))
    except Exception as error:  # noqa: BLE001
        print(f"[error] {error}", file=sys.stderr)
        return 1
    print(f"Acertijos generados: {len(rutas)}")
    return 0 if rutas else 1


if __name__ == "__main__":
    sys.exit(main())
