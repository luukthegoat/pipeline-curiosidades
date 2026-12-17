"""Herramientas del agente del canal: lo que el agente (Claude, en sus pasadas programadas) usa para llevar el canal.

Cada orden imprime JSON para que el agente lo lea. Todo lo que cambia algo queda apuntado en
salida/agente/acciones.jsonl (qué, cuándo y por qué), para poder revisarlo o deshacerlo desde YouTube Studio.

Uso:
    python scripts/agente.py resumen                       # canal, vídeos, estadísticas por tipo, por revisar…
    python scripts/agente.py comentarios [--horas N]       # sin --horas: desde la última pasada (mínimo 48 h)
    python scripts/agente.py responder <id_comentario> "texto" --motivo "…"
    python scripts/agente.py moderar <id_comentario> published|heldForReview|rejected [--bloquear] --motivo "…"
    python scripts/agente.py editar <id_video> [--titulo …] [--descripcion …] [--etiquetas a,b,c] --motivo "…"
    python scripts/agente.py privado <id_video> --motivo "…"
    python scripts/agente.py memoria "texto"               # sustituye la memoria del agente (lo que sale en resumen)
    python scripts/agente.py nota "texto"                  # añade al historial de notas (no sale entero en resumen)
    python scripts/agente.py avisar "título" "texto" [--clave tema]   # con clave: como mucho 1 aviso al día por tema

Salvaguardas (en el código, no solo en las instrucciones):
  - Nunca borra vídeos: lo más fuerte que hace con uno es dejarlo privado (se deshace desde Studio). Los comentarios
    «rejected» quedan ocultos, no borrados.
  - Cuota de YouTube: cada orden apunta lo que gasta y se niega a pasar del presupuesto del día, que deja sitio a
    las subidas del piloto (1.600 unidades cada una de las 10.000 diarias).
  - No contesta dos veces al mismo comentario ni edita dos veces el mismo vídeo (salvo --forzar).
"""
import argparse
import json
import os
import statistics
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
os.chdir(RAIZ)  # los demás scripts usan rutas relativas a la raíz del proyecto

from googleapiclient.discovery import build  # noqa: E402
from googleapiclient.errors import HttpError  # noqa: E402

import avisos  # noqa: E402
import canal  # noqa: E402
import programados  # noqa: E402
import subir_youtube as yt  # noqa: E402

CARPETA = RAIZ / "salida" / "agente"
ACCIONES = CARPETA / "acciones.jsonl"
NOTAS = CARPETA / "notas.md"          # historial (crece; solo sale el final en resumen)
MEMORIA = CARPETA / "memoria.md"      # lo que el agente quiere recordar: se sustituye entero en cada pasada
ESTADO = CARPETA / "estado.json"      # cuota gastada, última lectura de comentarios, avisos enviados
TRABAJO = RAIZ / "salida" / "_trabajo"
GUIONES = RAIZ / "salida" / "guiones"
MAX_MEMORIA = 4000

# Lo que cuesta cada llamada a la API de YouTube (unidades de la cuota diaria de 10.000)
COSTE = {"lista": 1, "escribir": 50}
CUOTA_DIA = 10000
SUBIDA = 1600
MARGEN = 500  # para la app (estadísticas) y por si acaso

for _flujo in (sys.stdout, sys.stderr):
    if hasattr(_flujo, "reconfigure"):
        _flujo.reconfigure(encoding="utf-8", errors="replace")


class SinCuota(Exception):
    """El agente ya ha gastado lo que le toca hoy de la cuota de YouTube."""


def _leer_json(ruta: Path, defecto):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defecto


def _estado() -> dict:
    return _leer_json(ESTADO, {})


def _guardar_estado(estado: dict) -> None:
    CARPETA.mkdir(parents=True, exist_ok=True)
    ESTADO.write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")


# --- Cuota ------------------------------------------------------------------------------------------

def subidas_previstas() -> int:
    """Cuántos vídeos sube el piloto al día con la configuración actual (lo que hay que dejarle de cuota)."""
    config = _leer_json(RAIZ / "piloto.json", {})
    if not config.get("activo"):
        return 0
    n = sum(1 for t in ("efemeride", "acertijo", "futbol") if config.get(t))
    n += 2 if config.get("actualidad") else 0  # mañana y noche
    n += 6 if config.get("gta6") else 0
    n += 1  # el piloto usa la subida que sobra para dejar vídeos hechos por adelantado (scripts/piloto.py)
    return min(n, programados.MAX_SUBIDAS_DIA)


def presupuesto() -> dict:
    """Lo que el agente puede gastar hoy (día de cuota de YouTube) y lo que lleva."""
    dia = programados.inicio_cuota().isoformat(timespec="minutes")
    cuota = _estado().get("cuota", {})
    gastado = cuota.get("unidades", 0) if cuota.get("dia") == dia else 0
    limite = max(300, min(2000, CUOTA_DIA - SUBIDA * subidas_previstas() - MARGEN))
    return {"dia_desde": dia, "gastado": gastado, "limite": limite, "queda": max(0, limite - gastado),
            "respuestas_que_caben": max(0, limite - gastado) // COSTE["escribir"]}


def _gastar(tipo: str, veces: int = 1) -> None:
    """Apunta el gasto; si es una escritura y no cabe, no deja hacerla."""
    p = presupuesto()
    unidades = COSTE[tipo] * veces
    if tipo == "escribir" and unidades > p["queda"]:
        raise SinCuota(f"sin cuota para el agente hoy: lleva {p['gastado']} de {p['limite']} unidades "
                       "(el resto es para las subidas del piloto). Déjalo para la siguiente pasada.")
    estado = _estado()
    estado["cuota"] = {"dia": p["dia_desde"], "unidades": p["gastado"] + unidades}
    _guardar_estado(estado)


# --- Utilidades -------------------------------------------------------------------------------------

def _youtube():
    return build("youtube", "v3", credentials=yt.credenciales(), cache_discovery=False)


def _id_canal(youtube) -> str:
    _gastar("lista")
    return youtube.channels().list(part="id", mine=True).execute()["items"][0]["id"]


def acciones() -> list:
    lista = []
    try:
        for linea in ACCIONES.read_text(encoding="utf-8").splitlines():
            try:
                lista.append(json.loads(linea))
            except ValueError:
                continue
    except OSError:
        pass
    return lista


def _apuntar(accion: str, **datos) -> None:
    CARPETA.mkdir(parents=True, exist_ok=True)
    fila = {"cuando": datetime.now().isoformat(timespec="seconds"), "accion": accion, **datos}
    with ACCIONES.open("a", encoding="utf-8") as archivo:
        archivo.write(json.dumps(fila, ensure_ascii=False) + "\n")


def _imprimir(datos) -> None:
    print(json.dumps(datos, ensure_ascii=False, indent=1))


def tipo_de(guion: dict) -> str:
    propios = guion.get("clips_propios") or {}
    if propios.get("quiz"):
        return "quiz_gta"
    if propios.get("personaje"):
        return "gta6"
    for tipo in ("acertijo", "futbol", "actualidad"):
        if guion.get(tipo):
            return tipo
    if guion.get("grabacion") or propios.get("grabacion"):
        return "grabacion"
    if guion.get("anio_evento"):
        return "efemeride"
    return "otro"


def indice_guiones() -> dict:
    """{id del vídeo en YouTube: {tipo, guion (nombre), ruta}} de todos los guiones subidos."""
    indice = {}
    for ruta in GUIONES.glob("*.json"):
        guion = _leer_json(ruta, {})
        id_video = (guion.get("youtube") or {}).get("id")
        if id_video:
            tipo = tipo_de(guion)
            if tipo == "otro" and "_gta6_" in ruta.name:
                tipo = "gta6"
            indice[id_video] = {"tipo": tipo, "guion": ruta.stem, "ruta": ruta}
    return indice


def _horas_desde(iso: str):
    if not iso:
        return None
    return round((datetime.now(timezone.utc) - datetime.fromisoformat(iso.replace("Z", "+00:00"))).total_seconds()
                 / 3600, 1)


# --- Resumen ---------------------------------------------------------------------------------------

def videos_recientes(youtube, cuantos: int = 50) -> list:
    """Los últimos vídeos del canal (también privados y programados) con estadísticas, retención y tipo."""
    _gastar("lista", 3)
    subidas = youtube.channels().list(part="contentDetails", mine=True).execute()["items"][0][
        "contentDetails"]["relatedPlaylists"]["uploads"]
    elementos = youtube.playlistItems().list(part="contentDetails", playlistId=subidas,
                                            maxResults=min(cuantos, 50)).execute().get("items", [])
    ids = [e["contentDetails"]["videoId"] for e in elementos]
    if not ids:
        return []
    respuesta = youtube.videos().list(part="snippet,status,statistics,contentDetails", id=",".join(ids)).execute()
    retencion = yt.retencion().get("videos", {})
    indice = indice_guiones()
    lista = []
    for v in respuesta.get("items", []):
        s, e, st = v["snippet"], v["status"], v.get("statistics", {})
        ret = retencion.get(v["id"], {})
        sale = e.get("publishAt") if e.get("privacyStatus") == "private" and e.get("publishAt") else s.get("publishedAt")
        lista.append({
            "id": v["id"], "tipo": indice.get(v["id"], {}).get("tipo", "?"), "titulo": s["title"],
            "publicado": sale, "horas_publicado": _horas_desde(sale),
            "privacidad": e.get("privacyStatus"), "programado_para": e.get("publishAt"),
            "duracion": v["contentDetails"].get("duration"),
            "vistas": int(st.get("viewCount", 0)), "me_gusta": int(st.get("likeCount", 0)),
            "comentarios": int(st.get("commentCount", 0)),
            "se_quedan_pct": ret.get("se_quedan"), "visto_pct": ret.get("visto_pct"),
        })
    lista.sort(key=lambda v: v["publicado"] or "", reverse=True)
    return lista


def estadisticas_por_tipo(videos: list) -> dict:
    """Mediana de vistas de los últimos 20 públicos con más de 48 h, y por tipo de vídeo."""
    maduros = [v for v in videos if v["privacidad"] == "public" and (v["horas_publicado"] or 0) >= 48]
    por_tipo = {}
    for v in maduros:
        por_tipo.setdefault(v["tipo"], []).append(v)
    return {
        "mediana_ultimos_20": statistics.median([v["vistas"] for v in maduros[:20]]) if maduros else None,
        "por_tipo": {t: {"videos": len(vs), "mediana_vistas": statistics.median([v["vistas"] for v in vs]),
                         "se_quedan_pct_medio": round(statistics.mean([v["se_quedan_pct"] for v in vs
                                                                       if v["se_quedan_pct"] is not None]))
                         if any(v["se_quedan_pct"] is not None for v in vs) else None}
                     for t, vs in sorted(por_tipo.items())},
    }


def efecto_ediciones(videos: list) -> dict:
    """¿Sirven de algo los cambios de título? Vistas al editar frente a ahora (solo las ediciones que lo guardaron)."""
    actuales = {v["id"]: v["vistas"] for v in videos}
    filas = []
    for a in acciones():
        if a.get("accion") == "editar" and a.get("vistas_al_editar") is not None and a.get("video") in actuales:
            filas.append({"video": a["video"], "cuando": a["cuando"][:16], "antes": a["vistas_al_editar"],
                          "ahora": actuales[a["video"]], "ganadas": actuales[a["video"]] - a["vistas_al_editar"]})
    todas = [a for a in acciones() if a.get("accion") == "editar"]
    return {"ediciones_totales": len(todas), "medidas": filas[-15:],
            "vistas_ganadas_mediana": statistics.median([f["ganadas"] for f in filas]) if filas else None,
            "nota": "Las ediciones antiguas no guardaban las vistas: solo se mide desde el 17-dic-2026."}


def por_revisar(videos: list) -> list:
    """Los vídeos programados que aún no han salido: su guion, para revisarlo ANTES de que se publique."""
    indice = indice_guiones()
    lista = []
    for v in videos:
        if not (v["privacidad"] == "private" and v["programado_para"]):
            continue
        guion = _leer_json(indice[v["id"]]["ruta"], {}) if v["id"] in indice else {}
        lista.append({
            "id": v["id"], "tipo": v["tipo"], "titulo": v["titulo"], "sale_en_horas": -(v["horas_publicado"] or 0),
            "narracion": " ".join(e.get("narracion", "") for e in guion.get("escenas", [])),
            "frases_sin_respaldo": guion.get("sin_respaldo") or [],
            "fuentes": [f if isinstance(f, str) else f.get("url") or f.get("titulo") for f in guion.get("fuentes", [])][:5],
            "revisado_antes": any(a.get("video") == v["id"] and a.get("accion") in ("revisado", "editar")
                                  for a in acciones()),
        })
    return lista


def cola_programados() -> list:
    datos = _leer_json(TRABAJO / "programados.json", {"videos": []})
    return [{k: v.get(k) for k in ("nombre", "hora", "estado", "error") if v.get(k) is not None}
            for v in datos.get("videos", []) if v.get("estado") != "en_youtube" or v.get("hora", "") >= (
                datetime.now() - timedelta(days=1)).isoformat()][-15:]


def registro_piloto(lineas: int = 40) -> list:
    try:
        texto = (TRABAJO / "piloto_actualidad.log").read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    errores = [l for l in texto[-400:] if any(p in l.lower() for p in ("error", "falla", "ha fallado", "sincupo"))
               and "error: 0" not in l.lower()]
    return {"ultimas": texto[-lineas:], "errores_recientes": errores[-10:]}


def resumen() -> dict:
    youtube = _youtube()
    try:
        yt.actualizar_estadisticas()  # refresca retención y monetización (como mucho cada 6 h)
    except Exception as error:  # noqa: BLE001
        print(f"aviso: estadísticas sin refrescar: {error}", file=sys.stderr)
    videos = videos_recientes(youtube)
    estado = _estado()
    ultima = estado.get("ultima_pasada")
    estado["ultima_pasada"] = datetime.now().isoformat(timespec="minutes")
    _guardar_estado(estado)
    notas = NOTAS.read_text(encoding="utf-8") if NOTAS.exists() else ""
    return {
        "ahora": datetime.now().isoformat(timespec="minutes"),
        "pasada_anterior": ultima,
        "horas_sin_pasada": round((datetime.now() - datetime.fromisoformat(ultima)).total_seconds() / 3600, 1)
        if ultima else None,
        "canal": {"nombre": canal.NOMBRE, **yt.monetizacion()},
        "permiso_comentarios": yt.tiene_comentarios(),
        "cuota_agente": presupuesto(),
        "estadisticas": estadisticas_por_tipo(videos),
        "efecto_ediciones": efecto_ediciones(videos),
        "por_revisar_antes_de_publicar": por_revisar(videos),
        "videos": videos,
        "cola_programados": cola_programados(),
        "piloto_config": _leer_json(RAIZ / "piloto.json", {}),
        "registro_piloto": registro_piloto(),
        "avisos_enviados_24h": {k: v for k, v in estado.get("avisos", {}).items()
                                if datetime.now() - datetime.fromisoformat(v) < timedelta(hours=24)},
        "memoria": MEMORIA.read_text(encoding="utf-8") if MEMORIA.exists() else "",
        "ultimas_notas": notas[-1200:],
    }


# --- Comentarios -----------------------------------------------------------------------------------

def _sin_permiso_comentarios():
    if not yt.tiene_comentarios():
        raise SystemExit("Falta el permiso de comentarios: vuelve a conectar el canal con "
                         "«python scripts/subir_youtube.py --conectar» (o Ajustes → YouTube en la app).")


def _texto(snippet: dict) -> str:
    return snippet.get("textOriginal") or snippet.get("textDisplay") or ""


def comentarios(horas: int = 0) -> list:
    """Hilos con actividad desde la última lectura (mínimo 48 h, para no perder nada si una pasada no se hizo).

    «pendiente»: el último mensaje del hilo no es del canal (también cuando alguien contesta a una respuesta del
    canal). Las respuestas llevan su id, por si alguna es spam y hay que moderarla."""
    _sin_permiso_comentarios()
    estado = _estado()
    if not horas:
        leida = estado.get("comentarios_leidos")
        horas = 48 if not leida else max(48, int((datetime.now() - datetime.fromisoformat(leida)).total_seconds()
                                                  // 3600) + 6)
    youtube = _youtube()
    mi_canal = _id_canal(youtube)
    desde = datetime.now(timezone.utc) - timedelta(hours=horas)
    respondidos = {a.get("comentario") for a in acciones() if a.get("accion") == "responder"}
    titulos, resultado = {}, []
    for estado_mod in ("published", "heldForReview", "likelySpam"):
        pagina = None
        while True:
            _gastar("lista")
            try:
                respuesta = youtube.commentThreads().list(
                    part="snippet,replies", allThreadsRelatedToChannelId=mi_canal, maxResults=100,
                    moderationStatus=estado_mod, order="time", pageToken=pagina, textFormat="plainText").execute()
            except HttpError as error:
                resultado.append({"error": f"{estado_mod}: {error}"})
                break
            viejo = False
            for hilo in respuesta.get("items", []):
                top = hilo["snippet"]["topLevelComment"]
                s = top["snippet"]
                hijas = sorted(hilo.get("replies", {}).get("comments", []), key=lambda r: r["snippet"]["publishedAt"])
                ultima = max([s["updatedAt"]] + [r["snippet"]["updatedAt"] for r in hijas])
                if datetime.fromisoformat(ultima.replace("Z", "+00:00")) < desde:
                    viejo = True
                    continue
                del_canal = lambda sn: (sn.get("authorChannelId") or {}).get("value") == mi_canal  # noqa: E731
                respuestas = [{"id": r["id"], "autor": r["snippet"].get("authorDisplayName"),
                               "es_el_canal": del_canal(r["snippet"]), "texto": _texto(r["snippet"]),
                               "fecha": r["snippet"].get("publishedAt")} for r in hijas]
                ultimo_es_canal = respuestas[-1]["es_el_canal"] if respuestas else del_canal(s)
                resultado.append({
                    "id": top["id"], "estado": estado_mod, "video": s.get("videoId"),
                    "autor": s.get("authorDisplayName"), "es_el_canal": del_canal(s), "texto": _texto(s),
                    "me_gusta": s.get("likeCount", 0), "fecha": s.get("publishedAt"), "respuestas": respuestas,
                    "total_respuestas": hilo["snippet"].get("totalReplyCount", 0),
                    "pendiente": not ultimo_es_canal and estado_mod == "published",
                    "ya_le_contesto_el_agente": top["id"] in respondidos,
                })
                titulos.setdefault(s.get("videoId"), None)
            pagina = respuesta.get("nextPageToken")
            if not pagina or viejo:
                break
    ids = [i for i in titulos if i]
    for i in range(0, len(ids), 50):
        _gastar("lista")
        for v in youtube.videos().list(part="snippet", id=",".join(ids[i:i + 50])).execute().get("items", []):
            titulos[v["id"]] = v["snippet"]["title"]
    quiz, indice = respuestas_quiz(), indice_guiones()
    for c in resultado:
        if "video" in c:
            c["titulo_video"] = titulos.get(c["video"])
            c["tipo_video"] = indice.get(c["video"], {}).get("tipo", "?")
            if c["video"] in quiz:  # la pregunta que se deja a los comentarios y su respuesta (no sale en el vídeo)
                c["quiz"] = quiz[c["video"]]
            if c["tipo_video"] == "acertijo":
                guion = _leer_json(indice[c["video"]]["ruta"], {})
                c["acertijo_solucion"] = (guion.get("acertijo") or {}).get("solucion")
    estado = _estado()
    estado["comentarios_leidos"] = datetime.now().isoformat(timespec="minutes")
    _guardar_estado(estado)
    return resultado


def respuestas_quiz() -> dict:
    """{id del vídeo en YouTube: {nivel, pregunta, opciones, respuesta, explicacion}} de los quiz de GTA."""
    resultado = {}
    for quiz in _leer_json(TRABAJO / "gta6_quiz.json", []):
        guion = _leer_json(GUIONES / f"{quiz.get('guion')}.json", {})
        id_video = (guion.get("youtube") or {}).get("id")
        abierta = next((q for q in quiz.get("preguntas", []) if q.get("en_comentarios")), None)
        if id_video and abierta:
            resultado[id_video] = {"nivel": quiz.get("nivel"), **{k: abierta.get(k) for k in
                                   ("pregunta", "opciones", "respuesta", "explicacion")}}
    return resultado


def responder(id_comentario: str, texto: str, motivo: str, forzar: bool = False) -> dict:
    _sin_permiso_comentarios()
    if not forzar and any(a.get("accion") == "responder" and a.get("comentario") == id_comentario
                          for a in acciones()):
        raise SystemExit("ya le has contestado a ese comentario (mira acciones.jsonl); usa --forzar solo si te ha "
                         "vuelto a escribir y la respuesta nueva va a su último mensaje")
    if len(texto) > 500:
        raise SystemExit("respuesta demasiado larga: 1 o 2 frases")
    _gastar("escribir")
    hecho = _youtube().comments().insert(part="snippet", body={
        "snippet": {"parentId": id_comentario, "textOriginal": texto}}).execute()
    _apuntar("responder", comentario=id_comentario, texto=texto, motivo=motivo, respuesta=hecho["id"])
    return {"ok": True, "id": hecho["id"], "cuota": presupuesto()}


def moderar(id_comentario: str, estado: str, bloquear: bool, motivo: str) -> dict:
    _sin_permiso_comentarios()
    extra = {"banAuthor": True} if bloquear and estado == "rejected" else {}
    _gastar("escribir")
    _youtube().comments().setModerationStatus(id=id_comentario, moderationStatus=estado, **extra).execute()
    _apuntar("moderar", comentario=id_comentario, estado=estado, bloquear=bool(extra), motivo=motivo)
    return {"ok": True}


# --- Vídeos ----------------------------------------------------------------------------------------

def editar(id_video: str, titulo: str, descripcion: str, etiquetas: str, motivo: str, forzar: bool = False) -> dict:
    if not forzar and any(a.get("accion") == "editar" and a.get("video") == id_video for a in acciones()):
        raise SystemExit("ese vídeo ya se editó una vez (mira acciones.jsonl): no se vuelve a tocar")
    youtube = _youtube()
    _gastar("lista")
    items = youtube.videos().list(part="snippet,statistics", id=id_video).execute().get("items")
    if not items:
        raise SystemExit("ese vídeo no está en el canal")
    snippet = items[0]["snippet"]
    antes = {k: snippet.get(k) for k in ("title", "description", "tags")}
    if titulo:
        if len(titulo) > 100:
            raise SystemExit("el título pasa de 100 caracteres")
        snippet["title"] = titulo
    if descripcion:
        snippet["description"] = descripcion
    if etiquetas:
        snippet["tags"] = [e.strip() for e in etiquetas.split(",") if e.strip()]
    cuerpo = {k: snippet[k] for k in ("title", "description", "tags", "categoryId", "defaultLanguage",
                                      "defaultAudioLanguage") if snippet.get(k) is not None}
    _gastar("escribir")
    youtube.videos().update(part="snippet", body={"id": id_video, "snippet": cuerpo}).execute()
    _apuntar("editar", video=id_video, antes=antes, despues={k: cuerpo.get(k) for k in ("title", "description", "tags")},
             vistas_al_editar=int(items[0].get("statistics", {}).get("viewCount", 0)), motivo=motivo)
    return {"ok": True}


def privado(id_video: str, motivo: str) -> dict:
    _gastar("lista")
    _gastar("escribir")
    estado = yt.cambiar_publicacion(id_video, "private")
    _apuntar("privado", video=id_video, motivo=motivo)
    return {"ok": True, "estado": estado.get("privacyStatus")}


def revisado(id_video: str, motivo: str) -> dict:
    """Apunta que un vídeo programado se ha revisado y está bien (para no volver a revisarlo). No gasta cuota."""
    _apuntar("revisado", video=id_video, motivo=motivo)
    return {"ok": True}


# --- Memoria y avisos ------------------------------------------------------------------------------

def memoria(texto: str) -> dict:
    texto = texto.strip()
    if len(texto) > MAX_MEMORIA:
        raise SystemExit(f"la memoria pasa de {MAX_MEMORIA} caracteres: resume (quita lo que ya no sirve)")
    CARPETA.mkdir(parents=True, exist_ok=True)
    MEMORIA.write_text(f"(actualizada el {datetime.now():%Y-%m-%d %H:%M})\n{texto}\n", encoding="utf-8")
    return {"ok": True, "caracteres": len(texto)}


def nota(texto: str) -> dict:
    CARPETA.mkdir(parents=True, exist_ok=True)
    with NOTAS.open("a", encoding="utf-8") as archivo:
        archivo.write(f"\n## {datetime.now():%Y-%m-%d %H:%M}\n{texto.strip()}\n")
    return {"ok": True}


def avisar(titulo: str, texto: str, clave: str = "") -> dict:
    estado = _estado()
    enviados = estado.setdefault("avisos", {})
    if clave and clave in enviados and datetime.now() - datetime.fromisoformat(enviados[clave]) < timedelta(hours=24):
        return {"ok": False, "motivo": f"ya se avisó de «{clave}» el {enviados[clave]}: como mucho uno al día"}
    ok = avisos.notificar(titulo, texto)
    if clave:
        enviados[clave] = datetime.now().isoformat(timespec="minutes")
        _guardar_estado(estado)
    return {"ok": ok}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Herramientas del agente del canal")
    sub = p.add_subparsers(dest="orden", required=True)
    sub.add_parser("resumen")
    sub.add_parser("cuota")
    c = sub.add_parser("comentarios")
    c.add_argument("--horas", type=int, default=0, help="por defecto, desde la última lectura (mínimo 48)")
    r = sub.add_parser("responder")
    r.add_argument("id")
    r.add_argument("texto")
    r.add_argument("--motivo", required=True)
    r.add_argument("--forzar", action="store_true")
    m = sub.add_parser("moderar")
    m.add_argument("id")
    m.add_argument("estado", choices=["published", "heldForReview", "rejected"])
    m.add_argument("--bloquear", action="store_true", help="además, bloquea al autor (solo con rejected)")
    m.add_argument("--motivo", required=True)
    e = sub.add_parser("editar")
    e.add_argument("id")
    e.add_argument("--titulo", default="")
    e.add_argument("--descripcion", default="")
    e.add_argument("--etiquetas", default="")
    e.add_argument("--motivo", required=True)
    e.add_argument("--forzar", action="store_true")
    v = sub.add_parser("privado")
    v.add_argument("id")
    v.add_argument("--motivo", required=True)
    rv = sub.add_parser("revisado")
    rv.add_argument("id")
    rv.add_argument("--motivo", required=True)
    me = sub.add_parser("memoria")
    me.add_argument("texto")
    n = sub.add_parser("nota")
    n.add_argument("texto")
    a = sub.add_parser("avisar")
    a.add_argument("titulo")
    a.add_argument("texto")
    a.add_argument("--clave", default="", help="tema del aviso: como mucho uno al día por clave")
    args = p.parse_args(argv)
    try:
        if args.orden == "resumen":
            _imprimir(resumen())
        elif args.orden == "cuota":
            _imprimir(presupuesto())
        elif args.orden == "comentarios":
            _imprimir(comentarios(args.horas))
        elif args.orden == "responder":
            _imprimir(responder(args.id, args.texto, args.motivo, args.forzar))
        elif args.orden == "moderar":
            _imprimir(moderar(args.id, args.estado, args.bloquear, args.motivo))
        elif args.orden == "editar":
            _imprimir(editar(args.id, args.titulo, args.descripcion, args.etiquetas, args.motivo, args.forzar))
        elif args.orden == "privado":
            _imprimir(privado(args.id, args.motivo))
        elif args.orden == "revisado":
            _imprimir(revisado(args.id, args.motivo))
        elif args.orden == "memoria":
            _imprimir(memoria(args.texto))
        elif args.orden == "nota":
            _imprimir(nota(args.texto))
        elif args.orden == "avisar":
            _imprimir(avisar(args.titulo, args.texto, args.clave))
    except SinCuota as error:
        print(f"[sin cuota] {error}", file=sys.stderr)
        return 3
    except HttpError as error:
        texto = str(error)
        if "quotaExceeded" in texto:
            print("[sin cuota] YouTube dice que se ha acabado la cuota de hoy: para y sigue en la siguiente pasada.",
                  file=sys.stderr)
            return 3
        print(f"[error de YouTube] {error}", file=sys.stderr)
        return 1
    except yt.SinConexion as error:
        print(f"[error] {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
