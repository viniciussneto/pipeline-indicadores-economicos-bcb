-- =============================================================================
-- Modelo Dimensional (Esquema Estrela) - Camada Gold
-- =============================================================================
-- Granularidade da fato: 1 linha = 1 indicador + 1 data + 1 valor
--
-- Por que esquema estrela aqui?
-- Indicadores economicos sao naturalmente series temporais, entao o modelo
-- mais natural e: uma tabela FATO com os valores numericos, e duas DIMENSOES
-- que descrevem o "contexto" de cada valor (qual indicador, qual data).
--
-- Desafio de modelagem documentado: indicadores tem periodicidades diferentes
-- (Selic e Dolar sao diarios, IPCA e IGP-M sao mensais). A fato fica na
-- granularidade mais fina (diaria) quando existe, e mensal quando e o caso
-- nativo do indicador -- ou seja, a granularidade real e "1 linha por
-- divulgacao do indicador", e quem identifica o periodo certo e a propria
-- data_referencia dentro de dim_tempo.
-- =============================================================================

-- -----------------------------------------------------------------------------
-- DIM_INDICADOR
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dim_indicador (
    indicador_id    INTEGER PRIMARY KEY,
    codigo          VARCHAR NOT NULL,      -- nome curto usado no pipeline (ex: 'selic')
    nome_completo   VARCHAR NOT NULL,      -- nome legivel (ex: 'Taxa Selic')
    unidade         VARCHAR,               -- ex: '% a.a.', 'R$', '% a.m.'
    periodicidade   VARCHAR                -- 'diaria' ou 'mensal'
);

-- -----------------------------------------------------------------------------
-- DIM_TEMPO
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dim_tempo (
    data_id         INTEGER PRIMARY KEY,   -- formato AAAAMMDD, ex: 20240102
    data_completa   DATE NOT NULL,
    ano             INTEGER NOT NULL,
    mes             INTEGER NOT NULL,
    dia             INTEGER NOT NULL,
    trimestre       INTEGER NOT NULL,
    nome_mes        VARCHAR NOT NULL,
    dia_semana      VARCHAR NOT NULL
);

-- -----------------------------------------------------------------------------
-- FATO_INDICADOR_VALOR
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS fato_indicador_valor (
    indicador_id    INTEGER NOT NULL REFERENCES dim_indicador (indicador_id),
    data_id         INTEGER NOT NULL REFERENCES dim_tempo (data_id),
    valor           DOUBLE NOT NULL,
    PRIMARY KEY (indicador_id, data_id)
);