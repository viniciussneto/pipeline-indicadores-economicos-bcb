"""
Etapa 4 - Orquestracao
------------------------
Encadeia as tres etapas do pipeline, na ordem correta:
    1) Ingestao       (Bronze)  -> ingestion/extract_bcb_api.py
    2) Transformacao  (Silver)  -> transformation/bronze_to_silver.py
    3) Modelagem      (Gold)    -> transformation/silver_to_gold.py

Em um cenario de producao real, essa orquestracao seria feita por uma
ferramenta dedicada como Airflow ou Databricks Workflows -- que cuidam de
coisas que este script simples nao cobre, como: reexecucao automatica em
caso de falha, alertas, paralelismo entre tarefas independentes, e um
historico/UI de execucoes passadas. Aqui, para fins de portfolio, um script
sequencial com tratamento de erro basico ja demonstra o conceito central
de orquestracao: rodar as etapas na ordem certa e parar se uma delas falhar.
"""

import logging
import sys
import time
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("orquestracao")

# Garante que os modulos das subpastas sejam encontrados
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR / "ingestion"))
sys.path.insert(0, str(BASE_DIR / "transformation"))


def rodar_etapa(nome_etapa: str, funcao) -> None:
    """Executa uma etapa do pipeline medindo tempo e tratando falhas."""
    logger.info("=" * 60)
    logger.info("INICIANDO ETAPA: %s", nome_etapa)
    logger.info("=" * 60)

    inicio = time.time()
    try:
        funcao()
    except Exception:
        logger.exception("Falha na etapa '%s'. Pipeline interrompido.", nome_etapa)
        sys.exit(1)

    duracao = time.time() - inicio
    logger.info("Etapa '%s' concluida em %.2f segundos.", nome_etapa, duracao)


def main() -> None:
    inicio_pipeline = time.time()
    logger.info("Pipeline de indicadores economicos - inicio da execucao")

    import extract_bcb_api
    import bronze_to_silver
    import silver_to_gold

    rodar_etapa("Ingestao (Bronze)", extract_bcb_api.main)
    rodar_etapa("Transformacao (Silver)", bronze_to_silver.main)
    rodar_etapa("Modelagem (Gold)", silver_to_gold.main)

    duracao_total = time.time() - inicio_pipeline
    logger.info("Pipeline concluido com sucesso em %.2f segundos.", duracao_total)


if __name__ == "__main__":
    main()