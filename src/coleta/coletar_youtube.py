import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List
from dotenv import load_dotenv
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

TERMOS_PESQUISA = [
    "Simples Nacional",
    "Lucro Presumido",
    "MEI desenquadramento",
    "reforma tributaria",
    "nota fiscal eletronica",
    "folha de pagamento",
    "trocar de contador",
    "BPO financeiro",
]


def obter_cliente_youtube(raiz_projeto: Path):
    load_dotenv(raiz_projeto / ".env")
    api_key = os.getenv("YOUTUBE_API_KEY", "").strip()
    if not api_key or api_key == "SUA_CHAVE_AQUI":
        raise ValueError("Configure YOUTUBE_API_KEY no arquivo .env antes de executar a coleta.")
    return build("youtube", "v3", developerKey=api_key)


def buscar_videos_e_comentarios(youtube, termo: str, max_videos: int = 5, max_comentarios: int = 20) -> List[Dict[str, Any]]:
    registos: List[Dict[str, Any]] = []

    busca = youtube.search().list(
        q=termo,
        part="id,snippet",
        type="video",
        relevanceLanguage="pt",
        maxResults=max_videos,
        order="relevance",
    ).execute()

    video_ids = [item["id"]["videoId"] for item in busca.get("items", []) if item.get("id", {}).get("videoId")]
    if not video_ids:
        return registos

    detalhes = youtube.videos().list(
        id=",".join(video_ids),
        part="snippet,statistics",
    ).execute()

    stats_por_video: Dict[str, Dict[str, Any]] = {}
    for item in detalhes.get("items", []):
        vid = item.get("id", "")
        snippet = item.get("snippet", {})
        stats = item.get("statistics", {})
        stats_por_video[vid] = {
            "titulo_video": snippet.get("title", ""),
            "canal": snippet.get("channelTitle", ""),
            "data_publicacao_video": snippet.get("publishedAt", ""),
            "visualizacoes": int(stats.get("viewCount", 0) or 0),
            "curtidas_video": int(stats.get("likeCount", 0) or 0),
            "total_comentarios_video": int(stats.get("commentCount", 0) or 0),
        }

    for vid, meta in stats_por_video.items():
        try:
            resp_comentarios = youtube.commentThreads().list(
                part="snippet",
                videoId=vid,
                maxResults=max_comentarios,
                textFormat="plainText",
            ).execute()

            for thread in resp_comentarios.get("items", []):
                top = thread.get("snippet", {}).get("topLevelComment", {})
                c_snip = top.get("snippet", {})
                registos.append(
                    {
                        "termo_busca": termo,
                        "coletado_em_utc": datetime.now(timezone.utc).isoformat(),
                        "video_id": vid,
                        "titulo_video": meta["titulo_video"],
                        "canal": meta["canal"],
                        "data_publicacao_video": meta["data_publicacao_video"],
                        "visualizacoes": meta["visualizacoes"],
                        "curtidas_video": meta["curtidas_video"],
                        "total_comentarios_video": meta["total_comentarios_video"],
                        "comment_id": top.get("id", ""),
                        "data_comentario": c_snip.get("publishedAt", ""),
                        "curtidas_comentario": int(c_snip.get("likeCount", 0) or 0),
                        "texto_comentario": c_snip.get("textDisplay", ""),
                    }
                )
        except HttpError:
            continue

    return registos


def executar_coleta(raiz_projeto: Path) -> None:
    pasta_saida = raiz_projeto / "data" / "raw"
    pasta_saida.mkdir(parents=True, exist_ok=True)
    youtube = obter_cliente_youtube(raiz_projeto)

    todos: List[Dict[str, Any]] = []
    for termo in TERMOS_PESQUISA:
        try:
            itens = buscar_videos_e_comentarios(youtube, termo=termo)
            print(f"[OK] '{termo}': {len(itens)} comentarios coletados.")
            todos.extend(itens)
        except HttpError as exc:
            print(f"[ERRO API] '{termo}': {exc}")

    unicos: Dict[str, Dict[str, Any]] = {}
    for item in todos:
        chave = item.get("comment_id") or f"{item.get('video_id')}_{len(unicos)}"
        if chave not in unicos:
            unicos[chave] = item

    final = list(unicos.values())
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    arq_jsonl = pasta_saida / f"youtube_raw_{timestamp}.jsonl"
    arq_csv = pasta_saida / f"youtube_raw_{timestamp}.csv"

    with arq_jsonl.open("w", encoding="utf-8") as f_j:
        for r in final:
            f_j.write(json.dumps(r, ensure_ascii=False) + "\n")

    colunas = [
        "termo_busca",
        "coletado_em_utc",
        "video_id",
        "titulo_video",
        "canal",
        "data_publicacao_video",
        "visualizacoes",
        "curtidas_video",
        "total_comentarios_video",
        "comment_id",
        "data_comentario",
        "curtidas_comentario",
        "texto_comentario",
    ]
    with arq_csv.open("w", encoding="utf-8", newline="") as f_c:
        escritor = csv.DictWriter(f_c, fieldnames=colunas)
        escritor.writeheader()
        escritor.writerows(final)

    print(f"Total unico salvo: {len(final)} registos.")
    print(f"CSV:   {arq_csv}")
    print(f"JSONL: {arq_jsonl}")


if __name__ == "__main__":
    executar_coleta(Path(__file__).resolve().parents[2])