"""Herramientas del agente del canal: lo que el agente (Claude, en sus pasadas programadas) usa para llevar el canal.

Cada orden imprime JSON para que el agente lo lea. Todo lo que cambia algo queda apuntado en
salida/agente/acciones.jsonl (qué, cuándo y por qué), para poder revisarlo o deshacerlo desde YouTube Studio.

Uso:
    python scripts/agente.py resumen                       # canal, vídeos recientes, piloto, cola y temas
    python scripts/agente.py comentarios [--horas 48]      # comentarios nuevos (publicados, en revisión y spam)
    python scripts/agente.py responder <id_comentario> "texto" --motivo "…"
    python scripts/agente.py moderar <id_comentario> published|heldForReview|rejected [--bloquear] --motivo "…"
    python scripts/agente.py editar <id_video> [--titulo …] [--descripcion …] [--etiquetas a,b,c] --motivo "…"
    python scripts/agente.py privado <id_video> --motivo "…"
    python scripts/agente.py nota "texto"                  # memoria del agente entre pasadas
    python scripts/agente.py avisar "título" "texto"       # notificación de Windows para el usuario

Nunca borra vídeos: lo más fuerte que puede hacer con uno es dejarlo privado (se deshace desde Studio).
Los comentarios «rejected» quedan ocultos, no borrados (se recuperan en Studio → Comentarios).
"""
import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))

import os  # noqa: E402

os.chdir(RAIZ)  # los demás scripts usan rutas relativas a la raíz del proyecto

from googleapiclient.discovery import build  # noqa: E402
from googleapiclient.errors import HttpError  # noqa: E402

import avisos  # noqa: E402
import canal  # noqa: E402
import subir_youtube as yt  # noqa: E402

CARPETA = RAIZ / "salida" / "agente"
ACCIONES = CARPETA / "acciones.jsonl"
NOTAS = CARPETA / "notas.md"
TRABAJO = RAIZ / "salida" / "_trabajo"

for _flujo in (sys.stdout, sys.stderr):
    if hasattr(_flujo, "reconfigure"):
        _flujo.reconfigure(encoding="utf-8", errors="replace")


def _youtube():
    return build("youtube", "v3", credentials=yt.credenciales(), cache_discovery=False)


def _id_canal(youtube) -> str:
    return youtube.channels().list(part="id", mine=True).execute()["items"][0]["id"]


def _apuntar(accion: str, **datos) -> None:
    CARPETA.mkdir(parents=True, exist_ok=True)
    fila = {"cuando": datetime.now().isoformat(timespec="seconds"), "accion": accion, **datos}
    with ACCIONES.open("a", encoding="utf-8") as archivo:
        archivo.write(json.dumps(fila, ensure_ascii=False) + "\n")


def _imprimir(datos) -> None:
    print(json.dumps(datos, ensure_ascii=False, indent=1))


def _leer_json(ruta: Path, defecto):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defecto


# --- Resumen ---------------------------------------------------------------------------------------

def videos_recientes(youtube, cuantos: int = 50) -> list:
    """Los últimos vídeos del canal (también privados y programados) con sus estadísticas y retención."""
    subidas = youtube.channels().list(part="contentDetails", mine=True).execute()["items"][0][
        "contentDetails"]["relatedPlaylists"]["uploads"]
    elementos = youtube.playlistItems().list(part="contentDetails", playlistId=subidas,
                                            maxResults=min(cuantos, 50)).execute().get("items", [])
    ids = [e["contentDetails"]["videoId"] for e in elementos]
    if not ids:
        return []
    respuesta = youtube.videos().list(part="snippet,status,statistics,contentDetails", id=",".join(ids)).execute()
    retencion = yt.retencion().get("videos", {})
    lista = []
    for v in respuesta.get("items", []):
        s, e, st = v["snippet"], v["status"], v.get("statistics", {})
        ret = retencion.get(v["id"], {})
        lista.append({
            "id": v["id"], "titulo": s["title"], "publicado": s.get("publishedAt"),
            "privacidad": e.get("privacyStatus"), "programado_para": e.get("publishAt"),
            "duracion": v["contentDetails"].get("duration"),
            "vistas": int(st.get("viewCount", 0)), "me_gusta": int(st.get("likeCount", 0)),
            "comentarios": int(st.get("commentCount", 0)),
            "se_quedan_pct": ret.get("se_quedan"), "visto_pct": ret.get("visto_pct"),
        })
    return lista


def temas_gta() -> dict:
    try:
        import gta6
        temas, hechos = gta6.material()["temas"], gta6.hechos()
        pendientes = [c for c in temas if c not in hechos]
        return {"total": len(temas), "pendientes": pendientes}
    except Exception as error:  # noqa: BLE001
        return {"error": str(error)}


def cola_programados() -> list:
    datos = _leer_json(TRABAJO / "programados.json", {"videos": []})
    return [{k: v.get(k) for k in ("nombre", "hora", "estado", "youtube", "error") if v.get(k) is not None}
            for v in datos.get("videos", [])][-15:]


def registro_piloto(lineas: int = 40) -> list:
    try:
        texto = (TRABAJO / "piloto_actualidad.log").read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    return texto[-lineas:]


def resumen() -> dict:
    youtube = _youtube()
    try:
        yt.actualizar_estadisticas()  # refresca retención y monetización (como mucho cada 6 h)
    except Exception as error:  # noqa: BLE001
        print(f"aviso: estadísticas sin refrescar: {error}", file=sys.stderr)
    return {
        "ahora": datetime.now().isoformat(timespec="minutes"),
        "canal": {"nombre": canal.NOMBRE, **yt.monetizacion()},
        "permiso_comentarios": yt.tiene_comentarios(),
        "videos": videos_recientes(youtube),
        "cola_programados": cola_programados(),
        "temas_gta6": temas_gta(),
        "piloto_config": _leer_json(RAIZ / "piloto.json", {}),
        "registro_piloto": registro_piloto(),
        "notas_del_agente": NOTAS.read_text(encoding="utf-8")[-4000:] if NOTAS.exists() else "",
    }


# --- Comentarios -----------------------------------------------------------------------------------

def _sin_permiso_comentarios():
    if not yt.tiene_comentarios():
        raise SystemExit("Falta el permiso de comentarios: vuelve a conectar el canal con "
                         "«python scripts/subir_youtube.py --conectar» (o Ajustes → YouTube en la app).")


def comentarios(horas: int = 48) -> list:
    _sin_permiso_comentarios()
    youtube = _youtube()
    mi_canal = _id_canal(youtube)
    desde = datetime.now(timezone.utc) - timedelta(hours=horas)
    titulos = {}
    resultado = []
    for estado in ("published", "heldForReview", "likelySpam"):
        pagina = None
        while True:
            try:
                respuesta = youtube.commentThreads().list(
                    part="snippet,replies", allThreadsRelatedToChannelId=mi_canal, maxResults=100,
                    moderationStatus=estado, order="time", pageToken=pagina, textFormat="plainText").execute()
            except HttpError as error:
                resultado.append({"error": f"{estado}: {error}"})
                break
            viejo = False
            for hilo in respuesta.get("items", []):
                s = hilo["snippet"]["topLevelComment"]["snippet"]
                ultima = max([s["updatedAt"]] + [r["snippet"]["updatedAt"]
                                                  for r in hilo.get("replies", {}).get("comments", [])])
                if datetime.fromisoformat(ultima.replace("Z", "+00:00")) < desde:
                    viejo = True
                    continue
                respuestas = [{"autor": r["snippet"].get("authorDisplayName"),
                               "es_el_canal": (r["snippet"].get("authorChannelId") or {}).get("value") == mi_canal,
                               "texto": r["snippet"].get("textOriginal") or r["snippet"].get("textDisplay")}
                              for r in hilo.get("replies", {}).get("comments", [])]
                resultado.append({
                    "id": hilo["snippet"]["topLevelComment"]["id"], "estado": estado,
                    "video": s.get("videoId"), "autor": s.get("authorDisplayName"),
                    "autor_canal": (s.get("authorChannelId") or {}).get("value"),
                    "es_el_canal": (s.get("authorChannelId") or {}).get("value") == mi_canal,
                    "texto": s.get("textOriginal") or s.get("textDisplay"), "me_gusta": s.get("likeCount", 0),
                    "fecha": s.get("publishedAt"), "respuestas": respuestas,
                    "ya_respondido": any(r["es_el_canal"] for r in respuestas),
                })
                titulos.setdefault(s.get("videoId"), None)
            pagina = respuesta.get("nextPageToken")
            if not pagina or viejo:
                break
    ids = [i for i in titulos if i]
    for i in range(0, len(ids), 50):
        for v in youtube.videos().list(part="snippet", id=",".join(ids[i:i + 50])).execute().get("items", []):
            titulos[v["id"]] = v["snippet"]["title"]
    quiz = respuestas_quiz()
    for c in resultado:
        if "video" in c:
            c["titulo_video"] = titulos.get(c["video"])
            if c["video"] in quiz:  # la pregunta que se deja a los comentarios y su respuesta (no sale en el vídeo)
                c["quiz"] = quiz[c["video"]]
    return resultado


def respuestas_quiz() -> dict:
    """{id del vídeo en YouTube: {nivel, pregunta, opciones, respuesta, explicacion}} de los quiz de GTA."""
    resultado = {}
    for quiz in _leer_json(TRABAJO / "gta6_quiz.json", []):
        guion = _leer_json(RAIZ / "salida" / "guiones" / f"{quiz.get('guion')}.json", {})
        id_video = (guion.get("youtube") or {}).get("id")
        abierta = next((q for q in quiz.get("preguntas", []) if q.get("en_comentarios")), None)
        if id_video and abierta:
            resultado[id_video] = {"nivel": quiz.get("nivel"), **{k: abierta.get(k) for k in
                                   ("pregunta", "opciones", "respuesta", "explicacion")}}
    return resultado


def responder(id_comentario: str, texto: str, motivo: str) -> dict:
    _sin_permiso_comentarios()
    hecho = _youtube().comments().insert(part="snippet", body={
        "snippet": {"parentId": id_comentario, "textOriginal": texto}}).execute()
    _apuntar("responder", comentario=id_comentario, texto=texto, motivo=motivo, respuesta=hecho["id"])
    return {"ok": True, "id": hecho["id"]}


def moderar(id_comentario: str, estado: str, bloquear: bool, motivo: str) -> dict:
    _sin_permiso_comentarios()
    extra = {"banAuthor": True} if bloquear and estado == "rejected" else {}
    _youtube().comments().setModerationStatus(id=id_comentario, moderationStatus=estado, **extra).execute()
    _apuntar("moderar", comentario=id_comentario, estado=estado, bloquear=bool(extra), motivo=motivo)
    return {"ok": True}


# --- Vídeos ----------------------------------------------------------------------------------------

def editar(id_video: str, titulo: str, descripcion: str, etiquetas: str, motivo: str) -> dict:
    youtube = _youtube()
    items = youtube.videos().list(part="snippet", id=id_video).execute().get("items")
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
    youtube.videos().update(part="snippet", body={"id": id_video, "snippet": cuerpo}).execute()
    _apuntar("editar", video=id_video, antes=antes,
             despues={k: cuerpo.get(k) for k in ("title", "description", "tags")}, motivo=motivo)
    return {"ok": True}


def privado(id_video: str, motivo: str) -> dict:
    estado = yt.cambiar_publicacion(id_video, "private")
    _apuntar("privado", video=id_video, motivo=motivo)
    return {"ok": True, "estado": estado.get("privacyStatus")}


# --- Memoria y avisos ------------------------------------------------------------------------------

def nota(texto: str) -> dict:
    CARPETA.mkdir(parents=True, exist_ok=True)
    with NOTAS.open("a", encoding="utf-8") as archivo:
        archivo.write(f"\n## {datetime.now():%Y-%m-%d %H:%M}\n{texto.strip()}\n")
    return {"ok": True}


def avisar(titulo: str, texto: str) -> dict:
    return {"ok": avisos.notificar(titulo, texto)}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Herramientas del agente del canal")
    sub = p.add_subparsers(dest="orden", required=True)
    sub.add_parser("resumen")
    c = sub.add_parser("comentarios")
    c.add_argument("--horas", type=int, default=48)
    r = sub.add_parser("responder")
    r.add_argument("id")
    r.add_argument("texto")
    r.add_argument("--motivo", required=True)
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
    v = sub.add_parser("privado")
    v.add_argument("id")
    v.add_argument("--motivo", required=True)
    n = sub.add_parser("nota")
    n.add_argument("texto")
    a = sub.add_parser("avisar")
    a.add_argument("titulo")
    a.add_argument("texto")
    args = p.parse_args(argv)
    try:
        if args.orden == "resumen":
            _imprimir(resumen())
        elif args.orden == "comentarios":
            _imprimir(comentarios(args.horas))
        elif args.orden == "responder":
            _imprimir(responder(args.id, args.texto, args.motivo))
        elif args.orden == "moderar":
            _imprimir(moderar(args.id, args.estado, args.bloquear, args.motivo))
        elif args.orden == "editar":
            _imprimir(editar(args.id, args.titulo, args.descripcion, args.etiquetas, args.motivo))
        elif args.orden == "privado":
            _imprimir(privado(args.id, args.motivo))
        elif args.orden == "nota":
            _imprimir(nota(args.texto))
        elif args.orden == "avisar":
            _imprimir(avisar(args.titulo, args.texto))
    except HttpError as error:
        print(f"[error de YouTube] {error}", file=sys.stderr)
        return 1
    except yt.SinConexion as error:
        print(f"[error] {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
