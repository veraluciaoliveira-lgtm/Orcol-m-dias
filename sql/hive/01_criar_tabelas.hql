CREATE DATABASE IF NOT EXISTS contabilidade_yt;
USE contabilidade_yt;

CREATE EXTERNAL TABLE IF NOT EXISTS comentarios_youtube_tratados (
    termo_busca STRING,
    video_id STRING,
    comment_id STRING,
    canal STRING,
    titulo_limpo STRING,
    comentario_limpo STRING,
    data_evento_iso STRING,
    ano_mes STRING,
    visualizacoes BIGINT,
    curtidas_video BIGINT,
    total_comentarios_video BIGINT,
    curtidas_comentario BIGINT,
    engajamento_total BIGINT,
    regime_tributario STRING,
    setor_empresarial STRING,
    sentimento_categoria STRING,
    oportunidade_consultiva STRING,
    processado_em_utc STRING
)
ROW FORMAT SERDE 'org.apache.hadoop.hive.serde2.OpenCSVSerde'
WITH SERDEPROPERTIES (
    "separatorChar" = ",",
    "quoteChar"     = "\"",
    "escapeChar"    = "\\"
)
STORED AS TEXTFILE
LOCATION '/user/hive/warehouse/contabilidade_yt/processed'
TBLPROPERTIES ("skip.header.line.count"="1");