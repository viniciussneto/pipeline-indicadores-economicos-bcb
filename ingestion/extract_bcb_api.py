"""
Etapa 1 - Ingestao (Bronze)
----------------------------
Consome a API SGS (Sistema Gerenciador de Series Temporais) do Banco Central
do Brasil e salva os dados BRUTOS localmente, sem nenhuma transformacao.

A API do BCB nao exige chave/autenticacao.
Documentacao: https://dadosabertos.bcb.gov.br/dataset/

Camada Bronze = dado cru, exatamente como veio da fonte.
Isso permite reprocessar tudo do zero se um bug for encontrado nas etapas
seguintes (Silver/Gold), sem precisar bater na API de novo.
"""

import json
import logging
import time
from datetime import datetime
from pathlib import Path

import requests

# ---------------------------------------------------------------------------
# Configuracao
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

BASE_URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"

# Series economicas que vamos ingerir.
# Para adicionar uma nova serie, basta incluir o codigo aqui.
# (Lista de codigos: https://www3.bcb.gov.br/sgspub/localizarseries/localizarSeries.do)
SERIES = {
    "selic": 11,        # Taxa Selic - diaria
    "dolar": 1,          # Dolar comercial (venda) - diaria
    "ipca": 433,         # IPCA (inflacao) - mensal
    "igpm": 189,         # IGP-M - mensal
}

# Pasta onde os dados brutos serao salvos (camada Bronze)
BRONZE_DIR = Path(__file__).resolve().parents[1] / "data" / "bronze"

# Janela de datas da consulta (formato exigido pela API: dd/mm/aaaa)
DATA_INICIAL = "01/01/2020"
DATA_FINAL = datetime.today().strftime("%d/%m/%Y")

# Numero de tentativas em caso de falha de rede
MAX_TENTATIVAS = 3
TIMEOUT_SEGUNDOS = 30

# A API do BCB bloqueia (403) requisicoes sem um User-Agent "de navegador".
# Isso e um comportamento comum em APIs publicas como medida anti-bot simples.
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    )
}


# ---------------------------------------------------------------------------
# Funcoes
# ---------------------------------------------------------------------------

def montar_url(codigo_serie: int) -> str:
    """Monta a URL da API com filtro de periodo e formato JSON."""
    url = BASE_URL.format(codigo=codigo_serie)
    return f"{url}?formato=json&dataInicial={DATA_INICIAL}&dataFinal={DATA_FINAL}"


def extrair_serie(nome: str, codigo: int) -> list[dict]:
    """
    Faz a requisicao para uma serie especifica, com retry simples
    em caso de erro de rede ou erro temporario da API.
    """
    url = montar_url(codigo)

    for tentativa in range(1, MAX_TENTATIVAS + 1):
        try:
            logger.info("Extraindo serie '%s' (codigo %s) - tentativa %s", nome, codigo, tentativa)
            resposta = requests.get(url, headers=HEADERS, timeout=TIMEOUT_SEGUNDOS)
            resposta.raise_for_status()
            dados = resposta.json()
            logger.info("Serie '%s' extraida com sucesso: %s registros", nome, len(dados))
            return dados

        except requests.exceptions.RequestException as erro:
            logger.warning("Falha na tentativa %s para a serie '%s': %s", tentativa, nome, erro)
            if tentativa == MAX_TENTATIVAS:
                logger.error("Numero maximo de tentativas atingido para a serie '%s'. Pulando.", nome)
                return []
            time.sleep(2 * tentativa)  # backoff simples

    return []


def salvar_bronze(nome: str, dados: list[dict]) -> None:
    """Salva os dados brutos em JSON, sem nenhuma transformacao."""
    if not dados:
        logger.warning("Nenhum dado para salvar na serie '%s'. Arquivo nao sera criado.", nome)
        return

    BRONZE_DIR.mkdir(parents=True, exist_ok=True)

    data_execucao = datetime.today().strftime("%Y%m%d")
    caminho_arquivo = BRONZE_DIR / f"{nome}_{data_execucao}.json"

    payload = {
        "metadata": {
            "serie": nome,
            "data_extracao": datetime.now().isoformat(),
            "fonte": "API SGS - Banco Central do Brasil",
            "url_consultada": montar_url(SERIES[nome]),
            "total_registros": len(dados),
        },
        "dados": dados,
    }

    with open(caminho_arquivo, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    logger.info("Arquivo salvo: %s", caminho_arquivo)


def main() -> None:
    logger.info("Iniciando ingestao da camada Bronze | periodo: %s a %s", DATA_INICIAL, DATA_FINAL)

    resumo = {}
    for nome, codigo in SERIES.items():
        dados = extrair_serie(nome, codigo)
        salvar_bronze(nome, dados)
        resumo[nome] = len(dados)

    logger.info("Ingestao finalizada. Resumo: %s", resumo)


if __name__ == "__main__":
    main()