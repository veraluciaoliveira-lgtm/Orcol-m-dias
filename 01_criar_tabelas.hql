
YOUTUBE_API_KEY=AIzaSyBS2t7K00qWlQAdya7Mg4nPt1MZOCXdkBs

notepad "C:\Users\verlu\projeto-contabilidade-youtube\src\processamento\limpar_transformar.py"
notepad "C:\Users\verlu\projeto-contabilidade-youtube\sql\hive\01_criar_tabelas.hql"
USE contabilidade_yt;

-- 1. Volume e Sazonalidade por Tema
SELECT
    ano_mes,
    termo_busca,
    COUNT(*) AS total_comentarios,
    COUNT(DISTINCT video_id) AS total_videos
FROM comentarios_youtube_tratados
GROUP BY ano_mes, termo_busca
ORDER BY ano_mes DESC, total_comentarios DESC;

-- 2. Engajamento e Intensidade das Dores
SELECT
    termo_busca,
    COUNT(*) AS total_comentarios,
    ROUND(AVG(visualizacoes), 1) AS media_visualizacoes,
    ROUND(AVG(curtidas_comentario), 1) AS media_curtidas_comentario,
    ROUND(AVG(engajamento_total), 1) AS media_engajamento_total
FROM comentarios_youtube_tratados
GROUP BY termo_busca
ORDER BY media_engajamento_total DESC;

-- 3. Segmentacao por Regime e Perfil Empresarial
SELECT
    regime_tributario,
    setor_empresarial,
    COUNT(*) AS total_mencoes
FROM comentarios_youtube_tratados
GROUP BY regime_tributario, setor_empresarial
ORDER BY total_mencoes DESC;

-- 4. Analise de Sentimento e Fatores de Insatisfacao
SELECT
    sentimento_categoria,
    termo_busca,
    COUNT(*) AS total_registros
FROM comentarios_youtube_tratados
GROUP BY sentimento_categoria, termo_busca
ORDER BY total_registros DESC;

-- 5. Oportunidades de Servicos Consultivos
SELECT
    oportunidade_consultiva,
    regime_tributario,
    COUNT(*) AS volume_demandas,
    ROUND(AVG(curtidas_comentario), 1) AS media_curtidas_comentario
FROM comentarios_youtube_tratados
GROUP BY oportunidade_consultiva, regime_tributario
ORDER BY volume_demandas DESC;