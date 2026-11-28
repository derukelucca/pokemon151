import duckdb
import pyarrow as pa

from silver.escrita import SCHEMAS

ORDEM_GOLD = (
    "dim_colecao",
    "dim_produto",
    "dim_data",
    "dim_acabamento",
    "fato_cambio_diario",
    "fato_preco_diario",
)

SERIES = """
    CASE
        WHEN nome LIKE 'SV%' THEN 'Scarlet & Violet'
        WHEN nome LIKE 'ME%' THEN 'Mega Evolution'
        ELSE 'Outra'
    END
"""

CATEGORIA_SELADO = """
    CASE
        WHEN tipo_produto <> 'selado' THEN NULL
        WHEN nome LIKE '%Booster Box%' THEN 'Booster Box'
        WHEN nome LIKE '%Elite Trainer Box%' THEN 'Elite Trainer Box'
        WHEN nome LIKE '%Booster Bundle%' THEN 'Booster Bundle'
        WHEN nome LIKE '%Mini Tin%' THEN 'Mini Tin'
        WHEN nome LIKE '%Collection%' THEN 'Collection'
        WHEN nome LIKE '%Blister%' THEN 'Blister'
        ELSE 'Outro'
    END
"""

DIA_SEMANA = """
    CASE isodow(data)
        WHEN 1 THEN 'Segunda'
        WHEN 2 THEN 'Terça'
        WHEN 3 THEN 'Quarta'
        WHEN 4 THEN 'Quinta'
        WHEN 5 THEN 'Sexta'
        WHEN 6 THEN 'Sábado'
        ELSE 'Domingo'
    END
"""

GOLD_SQL = {
    "dim_colecao": f"""
        SELECT
            CAST(group_id AS INTEGER) AS group_id,
            CAST(nome AS VARCHAR) AS nome,
            CAST(sigla AS VARCHAR) AS sigla,
            CAST(data_lancamento AS DATE) AS data_lancamento,
            CAST(responsavel AS VARCHAR) AS responsavel,
            CAST({SERIES} AS VARCHAR) AS serie
        FROM silver_colecao
    """,
    "dim_produto": f"""
        SELECT
            CAST(product_id AS INTEGER) AS product_id,
            CAST(group_id AS INTEGER) AS group_id,
            CAST(nome AS VARCHAR) AS nome,
            CAST(tipo_produto AS VARCHAR) AS tipo_produto,
            CAST({CATEGORIA_SELADO} AS VARCHAR) AS categoria_selado,
            CAST(raridade AS VARCHAR) AS raridade,
            CAST(numero AS VARCHAR) AS numero,
            CAST(image_url AS VARCHAR) AS image_url,
            CAST(url AS VARCHAR) AS url
        FROM silver_produto
    """,
    "dim_data": f"""
        WITH bordas AS (
            SELECT min(data) AS inicio, max(data) AS fim FROM (
                SELECT data FROM silver_preco_diario
                UNION ALL SELECT data FROM silver_cambio_diario
                UNION ALL SELECT data FROM silver_cdi_diario
            )
        ),
        calendario AS (
            SELECT CAST(unnest(generate_series(inicio, fim, INTERVAL 1 DAY)) AS DATE) AS data
            FROM bordas
        )
        SELECT
            CAST(data AS DATE) AS data,
            CAST({DIA_SEMANA} AS VARCHAR) AS dia_semana,
            CAST(weekofyear(data) AS INTEGER) AS semana,
            CAST(month(data) AS INTEGER) AS mes
        FROM calendario
    """,
    "dim_acabamento": """
        SELECT DISTINCT CAST(acabamento AS VARCHAR) AS acabamento
        FROM silver_preco_diario
        ORDER BY acabamento
    """,
    "fato_cambio_diario": """
        WITH dias AS (SELECT data FROM dim_data),
        ptax AS (
            SELECT d.data, c.data AS data_ptax, c.cotacao_compra, c.cotacao_venda
            FROM dias d
            ASOF LEFT JOIN silver_cambio_diario c ON d.data >= c.data
        )
        SELECT
            p.data,
            CAST(p.cotacao_compra AS DOUBLE) AS cotacao_compra,
            CAST(p.cotacao_venda AS DOUBLE) AS cotacao_venda,
            CAST(p.data_ptax AS DATE) AS data_ptax,
            CAST(COALESCE(cdi.taxa_dia, 0.0) AS DOUBLE) AS taxa_cdi_dia
        FROM ptax p
        LEFT JOIN silver_cdi_diario cdi ON cdi.data = p.data
        ORDER BY p.data
    """,
    "fato_preco_diario": """
        SELECT
            CAST(p.data AS DATE) AS data,
            CAST(p.product_id AS INTEGER) AS product_id,
            CAST(p.group_id AS INTEGER) AS group_id,
            CAST(p.acabamento AS VARCHAR) AS acabamento,
            CAST(p.market_price AS DOUBLE) AS market_price_usd,
            CAST(p.low_price AS DOUBLE) AS minimo_usd,
            CAST(p.mid_price AS DOUBLE) AS medio_usd,
            CAST(p.high_price AS DOUBLE) AS maximo_usd,
            CAST(c.cotacao_venda AS DOUBLE) AS cotacao_aplicada,
            CAST(c.data AS DATE) AS data_ptax,
            CAST(p.market_price * c.cotacao_venda AS DOUBLE) AS market_price_brl,
            CAST(p.low_price * c.cotacao_venda AS DOUBLE) AS minimo_brl,
            CAST(p.mid_price * c.cotacao_venda AS DOUBLE) AS medio_brl,
            CAST(p.high_price * c.cotacao_venda AS DOUBLE) AS maximo_brl,
            CAST(p.chave_raw AS VARCHAR) AS chave_raw
        FROM silver_preco_diario p
        ASOF JOIN silver_cambio_diario c ON p.data >= c.data
        ORDER BY p.data, p.product_id, p.acabamento
    """,
}


def registrar_silver(con: duckdb.DuckDBPyConnection, aceitos: dict[str, list[str]]) -> None:
    for tabela in SCHEMAS:
        nome = f"silver_{tabela}"
        caminhos = aceitos.get(tabela, [])
        if caminhos:
            lista = ", ".join(f"'{c}'" for c in caminhos)
            con.execute(
                f"CREATE OR REPLACE VIEW {nome} AS SELECT * FROM read_parquet([{lista}], hive_partitioning=false)"
            )
        else:
            con.register(nome, pa.Table.from_pylist([], schema=SCHEMAS[tabela]))


def construir(con: duckdb.DuckDBPyConnection) -> dict[str, pa.Table]:
    resultado = {}
    for tabela in ORDEM_GOLD:
        con.execute(f"CREATE OR REPLACE TABLE {tabela} AS {GOLD_SQL[tabela]}")
        resultado[tabela] = con.sql(f"SELECT * FROM {tabela}").to_arrow_table()
    return resultado
