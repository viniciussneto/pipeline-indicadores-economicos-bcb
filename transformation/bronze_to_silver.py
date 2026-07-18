"""
Etapa 2 - Transformacao (Silver)
---------------------------------
Le os arquivos brutos da camada Bronze (JSON), limpa e padroniza os dados,
e salva o resultado como Parquet na camada Silver.

Transformacoes aplicadas:
- Conversao de tipos (data -> datetime, valor -> float)
- Padronizacao de nomes de colunas
- Remocao de duplicatas
- Tratamento de valores nulos/invalidos
- Adicao de uma coluna 'indicador' para identificar a serie de origem
  (necessario porque na camada Silver vamos combinar todas as series
  em uma unica tabela "longa", que sera a base da modelagem na Gold)
"""

import json
import logging
from pathlib import Path

import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parents[1]
BRONZE_DIR = BASE_DIR / "data" / "bronze"
SILVER_DIR = BASE_DIR / "data" / "silver"


def listar_arquivo_mais_recente_por_serie() -> dict[str, Path]:
    """
    Na pasta bronze podem existir varios arquivos da mesma serie
    (um por dia de execucao, ex: selic_20260630.json, selic_20260701.json).
    Aqui pegamos sempre o mais recente de cada serie.
    """
    arquivos = sorted(BRONZE_DIR.glob("*.json"))
    mais_recente: dict[str, Path] = {}

    for arquivo in arquivos:
        # nome do arquivo no formato "{serie}_{AAAAMMDD}.json"
        nome_serie = arquivo.stem.rsplit("_", maxsplit=1)[0]
        mais_recente[nome_serie] = arquivo  # como esta ordenado, o ultimo sobrescreve

    return mais_recente


def carregar_serie(caminho_arquivo: Path) -> pd.DataFrame:
    """Le um arquivo bronze e retorna um DataFrame com os dados brutos."""
    with open(caminho_arquivo, encoding="utf-8") as f:
        payload = json.load(f)

    nome_serie = payload["metadata"]["serie"]
    df = pd.DataFrame(payload["dados"])

    if df.empty:
        logger.warning("Serie '%s' veio vazia em %s. Sera ignorada.", nome_serie, caminho_arquivo.name)
        return df

    df["indicador"] = nome_serie
    return df


def limpar_e_padronizar(df: pd.DataFrame) -> pd.DataFrame:
    """Aplica as transformacoes de limpeza/padronizacao."""
    df = df.copy()

    # Padroniza nomes de colunas
    df = df.rename(columns={"data": "data_referencia", "valor": "valor"})

    # Conversao de tipos
    df["data_referencia"] = pd.to_datetime(df["data_referencia"], format="%d/%m/%Y", errors="coerce")
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce")

    # Remove linhas onde a conversao falhou (dado invalido na origem)
    linhas_antes = len(df)
    df = df.dropna(subset=["data_referencia", "valor"])
    linhas_removidas = linhas_antes - len(df)
    if linhas_removidas > 0:
        logger.warning("Removidas %s linhas com data/valor invalido.", linhas_removidas)

    # Remove duplicatas (mesma serie + mesma data)
    df = df.drop_duplicates(subset=["indicador", "data_referencia"])

    # Ordena por indicador e data
    df = df.sort_values(["indicador", "data_referencia"]).reset_index(drop=True)

    return df[["indicador", "data_referencia", "valor"]]


def main() -> None:
    logger.info("Iniciando transformacao Bronze -> Silver")

    arquivos_por_serie = listar_arquivo_mais_recente_por_serie()
    if not arquivos_por_serie:
        logger.error("Nenhum arquivo encontrado em %s. Rode a Etapa 1 (ingestao) primeiro.", BRONZE_DIR)
        return

    dataframes = []
    for nome_serie, caminho in arquivos_por_serie.items():
        logger.info("Processando serie '%s' a partir de %s", nome_serie, caminho.name)
        df_bruto = carregar_serie(caminho)
        if df_bruto.empty:
            continue
        df_limpo = limpar_e_padronizar(df_bruto)
        dataframes.append(df_limpo)
        logger.info("Serie '%s': %s registros validos apos limpeza", nome_serie, len(df_limpo))

    if not dataframes:
        logger.error("Nenhuma serie valida para processar.")
        return

    df_final = pd.concat(dataframes, ignore_index=True)

    SILVER_DIR.mkdir(parents=True, exist_ok=True)
    caminho_saida = SILVER_DIR / "indicadores_economicos.parquet"
    df_final.to_parquet(caminho_saida, index=False)

    logger.info("Arquivo Silver salvo: %s (%s registros no total)", caminho_saida, len(df_final))
    logger.info("Resumo por indicador:\n%s", df_final.groupby("indicador").size().to_string())


if __name__ == "__main__":
    main()