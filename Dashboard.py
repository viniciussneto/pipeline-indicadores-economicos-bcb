"""
Etapa 5 - Dashboard (Consumo)
-------------------------------
Dashboard interativo em Streamlit que le diretamente do Data Warehouse
(DuckDB) criado na camada Gold, e permite explorar a evolucao dos
indicadores economicos.

Para rodar:
    streamlit run dashboard.py
"""

from pathlib import Path

import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
GOLD_DB = BASE_DIR / "data" / "gold" / "dw_indicadores.duckdb"

st.set_page_config(
    page_title="Indicadores Economicos - BCB",
    page_icon="📊",
    layout="wide",
)


@st.cache_data
def carregar_dados() -> pd.DataFrame:
    """
    Le a camada Gold via uma unica query que ja faz o JOIN entre
    fato_indicador_valor, dim_indicador e dim_tempo -- exatamente
    o tipo de consulta que um dashboard faria em producao.
    """
    con = duckdb.connect(str(GOLD_DB), read_only=True)
    query = """
        SELECT
            i.codigo AS indicador,
            i.nome_completo,
            i.unidade,
            i.periodicidade,
            t.data_completa AS data,
            t.ano,
            t.mes,
            t.nome_mes,
            f.valor
        FROM fato_indicador_valor f
        JOIN dim_indicador i ON i.indicador_id = f.indicador_id
        JOIN dim_tempo t ON t.data_id = f.data_id
        ORDER BY i.codigo, t.data_completa
    """
    df = con.execute(query).df()
    con.close()
    return df


def main() -> None:
    st.title("📊 Indicadores Economicos do Banco Central")
    st.caption(
        "Pipeline Bronze → Silver → Gold | Fonte: API SGS do Banco Central do Brasil"
    )

    if not GOLD_DB.exists():
        st.error(
            f"Banco de dados Gold nao encontrado em `{GOLD_DB}`. "
            "Rode `python main.py` primeiro para gerar o pipeline completo."
        )
        return

    df = carregar_dados()

    # ---------------------------------------------------------------
    # Barra lateral - filtros
    # ---------------------------------------------------------------
    st.sidebar.header("Filtros")

    indicadores_disponiveis = sorted(df["indicador"].unique())
    indicadores_selecionados = st.sidebar.multiselect(
        "Indicadores",
        options=indicadores_disponiveis,
        default=indicadores_disponiveis,
    )

    data_min, data_max = df["data"].min(), df["data"].max()
    periodo = st.sidebar.date_input(
        "Periodo",
        value=(data_min, data_max),
        min_value=data_min,
        max_value=data_max,
    )

    df_filtrado = df[df["indicador"].isin(indicadores_selecionados)]
    if len(periodo) == 2:
        inicio, fim = periodo
        df_filtrado = df_filtrado[
            (df_filtrado["data"] >= pd.Timestamp(inicio))
            & (df_filtrado["data"] <= pd.Timestamp(fim))
        ]

    if df_filtrado.empty:
        st.warning("Nenhum dado para os filtros selecionados.")
        return

    # ---------------------------------------------------------------
    # Cards com o valor mais recente de cada indicador
    # ---------------------------------------------------------------
    st.subheader("Ultimo valor disponivel")
    colunas = st.columns(len(indicadores_selecionados) or 1)

    for col, codigo in zip(colunas, sorted(indicadores_selecionados)):
        df_ind = df_filtrado[df_filtrado["indicador"] == codigo].sort_values("data")
        if df_ind.empty:
            continue
        ultimo = df_ind.iloc[-1]
        col.metric(
            label=f"{ultimo['nome_completo']} ({ultimo['unidade']})",
            value=f"{ultimo['valor']:.2f}",
            help=f"Referente a {ultimo['data'].strftime('%d/%m/%Y')}",
        )

    st.divider()

    # ---------------------------------------------------------------
    # Grafico de evolucao no tempo
    # ---------------------------------------------------------------
    st.subheader("Evolucao no tempo")
    fig = px.line(
        df_filtrado,
        x="data",
        y="valor",
        color="indicador",
        labels={"data": "Data", "valor": "Valor", "indicador": "Indicador"},
    )
    fig.update_layout(hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)

    # ---------------------------------------------------------------
    # Tabela detalhada
    # ---------------------------------------------------------------
    with st.expander("Ver dados detalhados"):
        st.dataframe(
            df_filtrado[["indicador", "nome_completo", "data", "valor", "unidade"]]
            .sort_values("data", ascending=False),
            use_container_width=True,
        )


if __name__ == "__main__":
    main()