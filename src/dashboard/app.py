import json
from pathlib import Path
from typing import Any, Dict, List
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Inteligencia Contabil - YouTube",
    layout="wide",
)


def carregar_dados_processados(raiz_projeto: Path) -> pd.DataFrame:
    pasta_proc = raiz_projeto / "data" / "processed"
    arquivos = sorted(pasta_proc.glob("youtube_processed_*.jsonl"))
    if not arquivos:
        return pd.DataFrame()

    registros: List[Dict[str, Any]] = []
    with arquivos[-1].open("r", encoding="utf-8") as f:
        for linha in f:
            linha = linha.strip()
            if linha:
                registros.append(json.loads(linha))
    return pd.DataFrame(registros)


def main() -> None:
    st.title("Inteligencia de Mercado Contabil - Dados Publicos do YouTube")
    st.caption("Projeto Integrador Extensionista | Apoio a decisao para escritorios contabeis")

    raiz = Path(__file__).resolve().parents[2]
    df = carregar_dados_processados(raiz)

    if df.empty:
        st.warning("Nenhum arquivo youtube_processed_*.jsonl encontrado em data/processed.")
        return

    st.sidebar.header("Filtros")
    temas = sorted(df["termo_busca"].dropna().unique().tolist())
    regimes = sorted(df["regime_tributario"].dropna().unique().tolist())
    sentimentos = sorted(df["sentimento_categoria"].dropna().unique().tolist())

    tema_sel = st.sidebar.multiselect("Tema de busca", temas, default=temas)
    regime_sel = st.sidebar.multiselect("Regime tributario", regimes, default=regimes)
    sent_sel = st.sidebar.multiselect("Sentimento / Dores", sentimentos, default=sentimentos)

    df_f = df[
        df["termo_busca"].isin(tema_sel)
        & df["regime_tributario"].isin(regime_sel)
        & df["sentimento_categoria"].isin(sent_sel)
    ].copy()

    c1, c2, c3 = st.columns(3)
    c1.metric("Comentarios analisados", len(df_f))
    c2.metric("Videos unicos", df_f["video_id"].nunique() if not df_f.empty else 0)
    c3.metric(
        "Media de curtidas no comentario",
        round(float(df_f["curtidas_comentario"].mean()), 1) if not df_f.empty else 0.0,
    )

    st.subheader("1. Volume e Sazonalidade por Tema")
    if not df_f.empty:
        sazonal = (
            df_f.groupby(["ano_mes", "termo_busca"], as_index=False)
            .agg(total_comentarios=("comment_id", "count"))
            .sort_values("ano_mes")
        )
        st.dataframe(sazonal, width="stretch")

    st.subheader("2. Engajamento e Intensidade das Dores")
    if not df_f.empty:
        engaj = (
            df_f.groupby("termo_busca", as_index=False)
            .agg(
                comentarios=("comment_id", "count"),
                media_curtidas_comentario=("curtidas_comentario", "mean"),
                media_visualizacoes=("visualizacoes", "mean"),
            )
            .sort_values("comentarios", ascending=False)
        )
        st.bar_chart(engaj.set_index("termo_busca")["comentarios"])
        st.dataframe(engaj, width="stretch")

    st.subheader("3. Segmentacao, Sentimento e Oportunidades Consultivas")
    if not df_f.empty:
        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown("**Por Regime Tributario e Setor**")
            st.dataframe(
                df_f.groupby(["regime_tributario", "setor_empresarial"], as_index=False)
                .agg(total=("comment_id", "count"))
                .sort_values("total", ascending=False),
                width="stretch",
            )
        with col_b:
            st.markdown("**Por Sentimento e Oportunidade Consultiva**")
            st.dataframe(
                df_f.groupby(["oportunidade_consultiva", "sentimento_categoria"], as_index=False)
                .agg(total=("comment_id", "count"))
                .sort_values("total", ascending=False),
                width="stretch",
            )

    st.subheader("Amostra dos Comentarios Tratados")
    st.dataframe(
        df_f[
            [
                "ano_mes",
                "termo_busca",
                "regime_tributario",
                "sentimento_categoria",
                "oportunidade_consultiva",
                "comentario_limpo",
            ]
        ].head(50),
        width="stretch",
    )


if __name__ == "__main__":
    main()