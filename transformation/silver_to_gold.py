"""
Etapa 3 - Modelagem dimensional (Gold)
----------------------------------------
Le o parquet da camada Silver, cria o banco DuckDB local (nosso "Data
Warehouse" sem precisar de nuvem) e popula o modelo estrela definido em
sql/ddl_modelo_estrela.sql: dim_indicador, dim_tempo e fato_indicador_valor.
"""

import logging
from pathlib import Path

import duckdb
import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parents[1]
SILVER_PARQUET = BASE_DIR / "data" / "silver" / "indicadores_economicos.parquet"
GOLD_DB = BASE_DIR / "data" / "gold" / "dw_indicadores.duckdb"
DDL_PATH = BASE_DIR / "sql" / "ddl_modelo_estrela.sql"

# Metadados descritivos de cada indicador (enriquecimento manual,
# tipico de uma dim_indicador -- esse tipo de informacao nao vem da API).
METADADOS_INDICADORES = {
    "selic":  {"nome_completo": "Taxa Selic",                    "unidade": "% a.a.", "periodicidade": "diaria"},
    "dolar":  {"nome_completo": "Dolar comercial (venda)",       "unidade": "R$",     "periodicidade": "diaria"},
    "ipca":   {"nome_completo": "IPCA - Inflacao",                "unidade": "% a.m.", "periodicidade": "mensal"},
    "igpm":   {"nome_completo": "IGP-M",                          "unidade": "% a.m.", "periodicidade": "mensal"},
}

NOMES_MES = {
    1: "Janeiro", 2: "Fevereiro", 3: "Marco", 4: "Abril", 5: "Maio", 6: "Junho",
    7: "Julho", 8: "Agosto", 9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro",
}
NOMES_DIA_SEMANA = {
    0: "Segunda-feira", 1: "Terca-feira", 2: "Quarta-feira", 3: "Quinta-feira",
    4: "Sexta-feira", 5: "Sabado", 6: "Domingo",
}


def construir_dim_indicador(df_silver: pd.DataFrame) -> pd.DataFrame:
    """Cria a dimensao de indicadores a partir dos codigos presentes na Silver."""
    codigos = sorted(df_silver["indicador"].unique())

    linhas = []
    for i, codigo in enumerate(codigos, start=1):
        meta = METADADOS_INDICADORES.get(codigo, {})
        linhas.append({
            "indicador_id": i,
            "codigo": codigo,
            "nome_completo": meta.get("nome_completo", codigo.upper()),
            "unidade": meta.get("unidade", ""),
            "periodicidade": meta.get("periodicidade", "desconhecida"),
        })

    return pd.DataFrame(linhas)


def construir_dim_tempo(df_silver: pd.DataFrame) -> pd.DataFrame:
    """Cria a dimensao de tempo a partir das datas distintas presentes na Silver."""
    datas = pd.to_datetime(df_silver["data_referencia"].unique())
    datas = sorted(datas)

    linhas = []
    for data in datas:
        linhas.append({
            "data_id": int(data.strftime("%Y%m%d")),
            "data_completa": data.date(),
            "ano": data.year,
            "mes": data.month,
            "dia": data.day,
            "trimestre": (data.month - 1) // 3 + 1,
            "nome_mes": NOMES_MES[data.month],
            "dia_semana": NOMES_DIA_SEMANA[data.weekday()],
        })

    return pd.DataFrame(linhas)


def construir_fato(df_silver: pd.DataFrame, dim_indicador: pd.DataFrame) -> pd.DataFrame:
    """Cria a tabela fato substituindo os codigos de texto pelas chaves substitutas (surrogate keys)."""
    mapa_indicador_id = dict(zip(dim_indicador["codigo"], dim_indicador["indicador_id"]))

    df_fato = df_silver.copy()
    df_fato["indicador_id"] = df_fato["indicador"].map(mapa_indicador_id)
    df_fato["data_id"] = pd.to_datetime(df_fato["data_referencia"]).dt.strftime("%Y%m%d").astype(int)

    return df_fato[["indicador_id", "data_id", "valor"]]


def main() -> None:
    logger.info("Iniciando modelagem Silver -> Gold")

    if not SILVER_PARQUET.exists():
        logger.error("Arquivo Silver nao encontrado em %s. Rode a Etapa 2 primeiro.", SILVER_PARQUET)
        return

    df_silver = pd.read_parquet(SILVER_PARQUET)
    logger.info("Silver carregada: %s registros", len(df_silver))

    dim_indicador = construir_dim_indicador(df_silver)
    dim_tempo = construir_dim_tempo(df_silver)
    fato = construir_fato(df_silver, dim_indicador)

    logger.info("dim_indicador: %s linhas | dim_tempo: %s linhas | fato: %s linhas",
                len(dim_indicador), len(dim_tempo), len(fato))

    GOLD_DB.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(GOLD_DB))

    # Cria as tabelas a partir do DDL versionado em sql/ddl_modelo_estrela.sql
    ddl = DDL_PATH.read_text(encoding="utf-8")
    con.execute(ddl)

    # Popula as tabelas (substitui o conteudo a cada execucao -- pipeline idempotente)
    con.execute("DELETE FROM fato_indicador_valor")
    con.execute("DELETE FROM dim_tempo")
    con.execute("DELETE FROM dim_indicador")

    con.register("df_dim_indicador", dim_indicador)
    con.execute("INSERT INTO dim_indicador SELECT * FROM df_dim_indicador")

    con.register("df_dim_tempo", dim_tempo)
    con.execute("INSERT INTO dim_tempo SELECT * FROM df_dim_tempo")

    con.register("df_fato", fato)
    con.execute("INSERT INTO fato_indicador_valor SELECT * FROM df_fato")

    con.close()
    logger.info("Camada Gold criada com sucesso em: %s", GOLD_DB)


if __name__ == "__main__":
    main()