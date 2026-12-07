import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List
import pandas as pd


def limpar_texto(texto: Any) -> str:
    if not isinstance(texto, str):
        return ""
    texto_limpo = re.sub(r"http\S+|www\.\S+", " ", texto)
    texto_limpo = re.sub(r"<[^>]+>", " ", texto_limpo)
    texto_limpo = re.sub(r"\s+", " ", texto_limpo).strip()
    return texto_limpo


def classificar_regime(texto_completo: str) -> str:
    t = texto_completo.lower()
    if "lucro presumido" in t:
        return "Lucro Presumido"
    if "simples nacional" in t or "das" in t or "anexo" in t:
        return "Simples Nacional"
    if "mei" in t or "microempreendedor" in t:
        return "MEI"
    return "Nao Identificado"


def classificar_setor(texto_completo: str) -> str:
    t = texto_completo.lower()
    if any(k in t for k in ["loja", "varejo", "comercio", "comércio", "estoque", "nota fiscal", "nfe"]):
        return "Comercio"
    if any(k in t for k in ["servico", "serviço", "consultoria", "agencia", "agência", "ti", "saude", "saúde"]):
        return "Servicos"
    if any(k in t for k in ["autonomo", "autônomo", "profissional liberal", "medico", "médico", "advogado", "engenheiro"]):
        return "Profissionais Liberais"
    return "Geral / Nao Especificado"


def classificar_sentimento(texto_limpo: str) -> str:
    t = texto_limpo.lower()
    termos_negativos = [
        "multa", "erro", "atraso", "caro", "absurdo", "problema", "dificil",
        "difícil", "nao consigo", "não consigo", "cobranca", "cobrança",
        "prejuizo", "prejuízo", "duvida", "dúvida", "bloqueio", "pessimo", "péssimo"
    ]
    termos_positivos = [
        "excelente", "otimo", "ótimo", "ajudou", "claro", "explicou bem",
        "resolvido", "obrigado", "valeu", "parabens", "parabéns"
    ]
    neg = sum(1 for p in termos_negativos if p in t)
    pos = sum(1 for p in termos_positivos if p in t)
    if neg > pos:
        return "Insatisfacao / Duvida Critica"
    if pos > neg:
        return "Positivo / Esclarecido"
    return "Neutro / Informativo"


def classificar_oportunidade_consultiva(texto_completo: str) -> str:
    t = texto_completo.lower()
    if any(k in t for k in ["desenquadramento", "faturamento", "aliquota", "alíquota", "regime", "planejamento", "reforma tributaria", "reforma tributária"]):
        return "Planejamento Tributario Preventivo"
    if any(k in t for k in ["fluxo de caixa", "financeiro", "bpo", "cobranca", "cobrança", "conciliacao", "conciliação", "folha"]):
        return "BPO Financeiro / Gestao Operacional"
    if any(k in t for k in ["contador", "trocar", "atraso", "regularizacao", "regularização", "pendencia", "pendência", "fiscal"]):
        return "Revisao Fiscal / Retencao e Onboarding"
    return "Conteudo Educativo / Prospeccao"


def processar_arquivo_mais_recente(raiz_projeto: Path) -> Path:
    pasta_raw = raiz_projeto / "data" / "raw"
    pasta_processed = raiz_projeto / "data" / "processed"
    pasta_processed.mkdir(parents=True, exist_ok=True)

    arquivos_jsonl = sorted(pasta_raw.glob("youtube_raw_*.jsonl"))
    if not arquivos_jsonl:
        raise FileNotFoundError(f"Nenhum arquivo youtube_raw_*.jsonl encontrado em {pasta_raw}")

    ultimo_jsonl = arquivos_jsonl[-1]
    registros: List[Dict[str, Any]] = []
    with ultimo_jsonl.open("r", encoding="utf-8") as f:
        for linha in f:
            linha = linha.strip()
            if linha:
                registros.append(json.loads(linha))

    df = pd.DataFrame(registros)
    if df.empty:
        raise ValueError("O arquivo bruto selecionado esta vazio.")

    df = df.drop_duplicates(subset=["comment_id"], keep="first").copy()

    df["titulo_limpo"] = df["titulo_video"].apply(limpar_texto)
    df["comentario_limpo"] = df["texto_comentario"].apply(limpar_texto)
    df["texto_analise"] = (df["titulo_limpo"] + " " + df["comentario_limpo"]).str.strip()

    dt_comentario = pd.to_datetime(df["data_comentario"], utc=True, errors="coerce")
    dt_video = pd.to_datetime(df["data_publicacao_video"], utc=True, errors="coerce")
    data_base = dt_comentario.fillna(dt_video)

    df["data_evento_iso"] = data_base.dt.strftime("%Y-%m-%dT%H:%M:%SZ").fillna("")
    df["ano_mes"] = data_base.dt.strftime("%Y-%m").fillna("sem-data")

    for col_num in ["visualizacoes", "curtidas_video", "total_comentarios_video", "curtidas_comentario"]:
        df[col_num] = pd.to_numeric(df[col_num], errors="coerce").fillna(0).astype(int)

    df["engajamento_total"] = df["visualizacoes"] + df["curtidas_video"] + df["curtidas_comentario"]

    df["regime_tributario"] = df["texto_analise"].apply(classificar_regime)
    df["setor_empresarial"] = df["texto_analise"].apply(classificar_setor)
    df["sentimento_categoria"] = df["comentario_limpo"].apply(classificar_sentimento)
    df["oportunidade_consultiva"] = df["texto_analise"].apply(classificar_oportunidade_consultiva)
    df["processado_em_utc"] = datetime.now(timezone.utc).isoformat()

    colunas_finais = [
        "termo_busca",
        "video_id",
        "comment_id",
        "canal",
        "titulo_limpo",
        "comentario_limpo",
        "data_evento_iso",
        "ano_mes",
        "visualizacoes",
        "curtidas_video",
        "total_comentarios_video",
        "curtidas_comentario",
        "engajamento_total",
        "regime_tributario",
        "setor_empresarial",
        "sentimento_categoria",
        "oportunidade_consultiva",
        "processado_em_utc",
    ]
    df_final = df[colunas_finais].copy()

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    caminho_csv = pasta_processed / f"youtube_processed_{timestamp}.csv"
    caminho_jsonl = pasta_processed / f"youtube_processed_{timestamp}.jsonl"

    df_final.to_csv(caminho_csv, index=False, encoding="utf-8")
    with caminho_jsonl.open("w", encoding="utf-8") as f_out:
        for row in df_final.to_dict(orient="records"):
            f_out.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"[OK] Registros tratados: {len(df_final)}")
    print(f"CSV processado:   {caminho_csv}")
    print(f"JSONL processado: {caminho_jsonl}")
    return caminho_csv


if __name__ == "__main__":
    processar_arquivo_mais_recente(Path(__file__).resolve().parents[2])