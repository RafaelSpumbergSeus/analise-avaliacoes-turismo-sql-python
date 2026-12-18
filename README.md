# Cidade Alfa | Pipeline de Analytics com SQL e Python

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![SQL](https://img.shields.io/badge/SQL-SQLite%20%2B%20Oracle%20script-4479A1?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Tests](https://img.shields.io/badge/tests-pytest-0A9EDC)](https://docs.pytest.org/)

**Projeto acadêmico de Analytics** que transforma um conjunto de dados relacionais de avaliações turísticas em indicadores por bairro e visualizações geográficas.

> **Contexto dos dados:** a base é uma massa de dados didática fornecida no projeto acadêmico. O script de origem contém registros e atualizações simuladas. Portanto, os resultados servem para demonstrar o pipeline e não representam avaliações reais nem permitem conclusões sobre bairros reais de São Paulo.

## Prévia\n\n![Distribuição das avaliações por bairro](docs/score_distribution.png)\n\nO pipeline também gera o [mapa interativo](outputs/neighborhood_map.html), o [resumo em CSV](outputs/neighborhood_summary.csv) e o [relatório de qualidade](outputs/data_quality_report.json). O HTML do mapa pode ser baixado e aberto localmente no navegador.\n\n## Problema analítico

A pergunta investigada é: **determinados bairros concentram avaliações mais altas dos pontos turísticos?**

Para respondê-la, o pipeline:
1. carrega o script SQL de origem em um banco SQLite temporário;
2. consulta as tabelas relacionadas com `JOINs` e uma CTE com função de janela;
3. valida as avaliações e registra problemas de qualidade;
4. calcula indicadores agregados por bairro;
5. exporta os resultados em CSV e JSON;
6. gera um gráfico de distribuição e um mapa HTML interativo;
7. opcionalmente publica o resumo em RedisJSON.

## Arquitetura

```text
sql/cria_avaliacao.sql
        |
        v
src/cidade_alfa/database.py  ---> SQLite em memória
        |
        v
src/cidade_alfa/queries.py   ---> SQL (JOIN + CTE + window function)
        |
        v
src/cidade_alfa/analysis.py  ---> validação + agregação com Pandas
        |
        +----> outputs/neighborhood_summary.csv
        +----> outputs/neighborhood_summary.json
        +----> outputs/data_quality_report.json
        |
        v
src/cidade_alfa/visualization.py
        +----> outputs/score_distribution.png
        +----> outputs/neighborhood_map.html
        |
        +----> src/cidade_alfa/redis_store.py (opcional)
```

## Tecnologias e competências

| Tecnologia | Aplicação no projeto |
|---|---|
| SQL / SQLite | DDL/DML, relacionamentos, `JOIN`, CTE e função de janela |
| Python | Orquestração do pipeline e integração entre componentes |
| Pandas | Tipagem, validação, limpeza e agregação |
| Matplotlib | Distribuição das notas por bairro |
| Folium | Mapa geográfico interativo |
| RedisJSON | Persistência opcional do resumo analítico |
| pytest | Testes automatizados das regras de qualidade e agregação |

## Resultado da execução de referência\n\nCom a semente padrão (`2026`), a execução atual carregou **11.045 avaliações**; após validação, **10.991** foram mantidas e **54** removidas (13 notas ausentes e 41 notas negativas). A média das notas válidas foi **6,91** em 21 bairros com avaliações.\n\nA distribuição de avaliações é bastante desigual entre bairros. Por isso, o ranking por média deve ser lido como uma descrição da massa simulada, não como uma comparação estatística robusta. Por exemplo, alguns bairros têm dezenas de avaliações, enquanto outros têm milhares.\n\n## Indicadores

Por bairro, são calculados:
- média das notas;
- desvio-padrão das notas;
- quantidade de avaliações válidas;
- quantidade de pontos turísticos distintos;
- ranking por média;
- comparação da média do bairro com a média geral.

As coordenadas exibidas no mapa são a **média simples das coordenadas dos pontos turísticos do bairro**. Isso é um centróide aproximado para visualização, não o limite geográfico oficial do bairro.

## Como executar

### 1. Criar ambiente e instalar dependências

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Executar o pipeline

Na raiz do repositório:

```bash
python -m pip install -e .
python -m cidade_alfa.pipeline
```

Se preferir executar sem instalar o pacote:

```bash
# Windows PowerShell
$env:PYTHONPATH = "src"
python -m cidade_alfa.pipeline

# macOS / Linux
PYTHONPATH=src python -m cidade_alfa.pipeline
```

Os arquivos serão gerados na pasta `outputs/`.

### 3. Executar os testes

```bash
pip install pytest
pytest -q
```

### 4. RedisJSON (opcional)

O pipeline funciona sem Redis. Para habilitar a publicação, configure as variáveis de ambiente a partir de `.env.example` e execute:

```bash
python -m cidade_alfa.pipeline --redis
```

O servidor Redis precisa disponibilizar o comando RedisJSON (`JSON.SET`).

## Qualidade e tratamento dos dados

A rotina de validação:
- converte datas e campos numéricos para tipos apropriados;
- identifica notas ausentes;
- identifica notas negativas e notas acima da escala de 0 a 10;
- identifica datas e coordenadas inválidas;
- verifica identificadores de avaliação duplicados;
- mantém apenas avaliações com nota entre 0 e 10 e campos essenciais válidos.

O relatório `data_quality_report.json` registra os totais recebidos, mantidos, removidos e os problemas identificados.

## Decisões e limitações

- O script original foi elaborado para Oracle Database. Para permitir execução local e reproduzível sem uma instância Oracle, o carregador adapta os comandos utilizados pelo conjunto didático para SQLite.
- A rotina de carga reproduz em Python o bloco PL/SQL de geração de comentários da categoria Alimentação.
- A semente aleatória padrão (`2026`) mantém a geração de dados reproduzível.
- A escala considerada válida para a análise é de 0 a 10. Notas negativas e nulas existem intencionalmente na massa de dados e são excluídas da média.
- A comparação entre bairros é descritiva. Não implica causalidade nem permite inferir qualidade turística real.
- A média simples das notas não pondera diferenças de perfil de avaliadores ou volume de exposição dos pontos turísticos.

## Estrutura do repositório

```text
.
├── docs/                  # imagens usadas na documentação\n├── data/                  # espaço para dados derivados (não versionados)
├── notebooks/
│   └── cidade_alfa_fase4_original.ipynb
├── outputs/               # resultados gerados localmente
├── sql/
│   ├── analytical_query.sql\n│   └── cria_avaliacao.sql
├── src/cidade_alfa/
│   ├── analysis.py
│   ├── database.py
│   ├── pipeline.py
│   ├── queries.py
│   ├── redis_store.py
│   └── visualization.py
├── tests/
│   └── test_analysis.py
├── .env.example
├── pyproject.toml
├── requirements.txt
└── README.md
```

## Próximas evoluções

- adicionar testes de integração para o carregamento SQL;
- incluir análise de sensibilidade para bairros com baixo volume de avaliações;
- separar consultas analíticas em arquivos SQL versionados;
- adicionar uma camada de dashboard para exploração dos indicadores.

---

# English

## Overview

An academic analytics project that transforms a relational dataset of tourist-attraction reviews into neighborhood-level indicators and geospatial visualizations.

The workflow uses SQL for relational extraction, Python and Pandas for data validation and aggregation, Matplotlib for score distributions, Folium for interactive mapping, and optional RedisJSON persistence.

**Data disclaimer:** the source is an academic, simulated dataset. Findings are illustrative and should not be interpreted as real-world assessments of São Paulo neighborhoods.

See the sections above for architecture, setup instructions, data-quality rules, and known limitations.
