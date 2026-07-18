📊 Pipeline de Indicadores Econômicos — Banco Central do Brasil

Pipeline de dados ponta a ponta que consome a API pública do Banco Central (SGS), processa e modela indicadores econômicos (Selic, Dólar, IPCA, IGP-M) seguindo a arquitetura Medallion (Bronze → Silver → Gold), e disponibiliza os dados em um dashboard interativo.

Projeto desenvolvido como portfólio para candidaturas a vagas de Engenheiro de Dados Júnior.


🎯 Objetivo

Responder perguntas como: "Como a Selic e o IPCA evoluíram juntos nos últimos anos?" ou "Qual a variação do dólar no período?" — a partir de dados públicos e oficiais do Banco Central, sem depender de nenhuma ferramenta paga ou serviço em nuvem.


🏗️ Arquitetura

API SGS (BCB)  →  Bronze (JSON)  →  Silver (Parquet)  →  Gold (DuckDB)  →  Dashboard (Streamlit)
  [requests]      [dado bruto]      [dado limpo]      [modelo estrela]      [Plotly]

CamadaO que fazTecnologiaBronzeIngestão dos dados brutos da API, sem transformaçãoPython + requestsSilverLimpeza, tipagem correta, remoção de duplicatasPandasGoldModelagem dimensional (esquema estrela)DuckDBConsumoDashboard interativoStreamlit + Plotly


⭐ Modelo dimensional (Gold)

Esquema estrela com uma tabela fato e duas dimensões:


fato_indicador_valor — grão: 1 linha por indicador + data
dim_indicador — metadados dos indicadores (nome, unidade, periodicidade)
dim_tempo — calendário (ano, mês, trimestre, dia da semana)


Desafio de modelagem resolvido: os indicadores têm periodicidades diferentes — Selic e Dólar são diários, IPCA e IGP-M são mensais. A fato foi desenhada na granularidade nativa de cada indicador (1 linha por divulgação), e é a própria dim_tempo que permite agregações e comparações consistentes entre indicadores de frequências distintas.

DDL completo em sql/ddl_modelo_estrela.sql.


📁 Estrutura do projeto

projeto-pipeline-dados/
├── main.py                      # Orquestra o pipeline completo (Bronze → Silver → Gold)
├── dashboard.py                 # Dashboard interativo (Streamlit)
├── requirements.txt
├── ingestion/
│   └── extract_bcb_api.py       # Etapa 1: ingestão via API do BCB
├── transformation/
│   ├── bronze_to_silver.py      # Etapa 2: limpeza e padronização
│   └── silver_to_gold.py        # Etapa 3: modelagem dimensional
├── sql/
│   ├── ddl_modelo_estrela.sql   # Definição do esquema estrela
│   └── queries_analiticas.sql   # Queries de exemplo sobre a camada Gold
└── data/                        # Gerado automaticamente ao rodar o pipeline
    ├── bronze/
    ├── silver/
    └── gold/


🚀 Como rodar

1. Clonar o repositório

bashgit clone https://github.com/viniciussneto/pipeline-indicadores-economicos-bcb.git

cd pipeline-indicadores-economicos-bcb

2. Criar ambiente virtual e instalar dependências

bashpython -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux

pip install -r requirements.txt

3. Rodar o pipeline completo

bashpython main.py

Isso executa as três etapas em sequência e gera o banco data/gold/dw_indicadores.duckdb.

4. Abrir o dashboard

bashstreamlit run dashboard.py


📈 Indicadores utilizados

IndicadorCódigo SGSPeriodicidadeTaxa Selic11DiáriaDólar comercial (venda)1DiáriaIPCA433MensalIGP-M189Mensal

Fonte: API SGS — Banco Central do Brasil

🛠️ Stack utilizada

Python | SQL | Pandas | DuckDB | Streamlit | Plotly | Modelagem Dimensional


👤 Autor

Vinícius
Estudante de Ciência da Computação | Formação em julho de 2027
Em busca de oportunidades como Engenheiro de Dados Júnior

Linkedin -> https://www.linkedin.com/in/vin%C3%ADcius-neto-93244ab7/?lipi=urn%3Ali%3Apage%3Ad_flagship3_profile_view_base_contact_details%3BxR9SuZXtRFuZp6kwFJI9qA%3D%3D

GitHub -> https://github.com/viniciussneto/pipeline-indicadores-economicos-bcb