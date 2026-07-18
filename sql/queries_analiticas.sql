-- =============================================================================
-- Queries analiticas de exemplo sobre a camada Gold
-- Rode com: duckdb data/gold/dw_indicadores.duckdb
-- =============================================================================

-- 1. Evolucao mensal da Selic
SELECT
    t.ano,
    t.mes,
    t.nome_mes,
    AVG(f.valor) AS selic_media_mes
FROM fato_indicador_valor f
JOIN dim_indicador i ON i.indicador_id = f.indicador_id
JOIN dim_tempo t ON t.data_id = f.data_id
WHERE i.codigo = 'selic'
GROUP BY t.ano, t.mes, t.nome_mes
ORDER BY t.ano, t.mes;

-- 2. Comparativo lado a lado: Selic x IPCA no mesmo mes/ano
-- (mostra a diferenca de periodicidade -- conceito documentado no DDL)
SELECT
    t.ano,
    t.mes,
    MAX(CASE WHEN i.codigo = 'selic' THEN f.valor END) AS selic,
    MAX(CASE WHEN i.codigo = 'ipca'  THEN f.valor END) AS ipca
FROM fato_indicador_valor f
JOIN dim_indicador i ON i.indicador_id = f.indicador_id
JOIN dim_tempo t ON t.data_id = f.data_id
WHERE i.codigo IN ('selic', 'ipca')
GROUP BY t.ano, t.mes
ORDER BY t.ano, t.mes;

-- 3. Variacao do dolar no periodo (primeiro vs ultimo valor disponivel)
SELECT
    MIN(t.data_completa) AS data_inicial,
    MAX(t.data_completa) AS data_final,
    FIRST(f.valor ORDER BY t.data_completa) AS dolar_inicial,
    LAST(f.valor ORDER BY t.data_completa) AS dolar_final,
    ROUND(
        (LAST(f.valor ORDER BY t.data_completa) / FIRST(f.valor ORDER BY t.data_completa) - 1) * 100,
        2
    ) AS variacao_percentual
FROM fato_indicador_valor f
JOIN dim_indicador i ON i.indicador_id = f.indicador_id
JOIN dim_tempo t ON t.data_id = f.data_id
WHERE i.codigo = 'dolar';

-- 4. Catalogo de indicadores disponiveis (util pra documentacao/README)
SELECT codigo, nome_completo, unidade, periodicidade
FROM dim_indicador
ORDER BY codigo;