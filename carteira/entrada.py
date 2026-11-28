from datetime import date

import duckdb

from carteira.avaliacao import Cambio
from coleta.config import GROUP_ID


def _caminho(base: str, tabela: str) -> str:
    return f"{base}/gold/group_id={GROUP_ID}/{tabela}.parquet"


def ler_gold(
    con: duckdb.DuckDBPyConnection, base: str
) -> tuple[dict[int, dict], list[tuple[date, int, str, float | None]], dict[date, Cambio]]:
    produtos = {
        linha["product_id"]: linha
        for linha in con.sql(
            f"SELECT product_id, nome, tipo_produto, raridade "
            f"FROM read_parquet('{_caminho(base, 'dim_produto')}', hive_partitioning=false) "
            f"WHERE group_id = {GROUP_ID}"
        )
        .to_arrow_table()
        .to_pylist()
    }
    precos = [
        (
            linha["data"],
            linha["product_id"],
            linha["acabamento"],
            linha["market_price_usd"],
        )
        for linha in con.sql(
            f"SELECT data, product_id, acabamento, market_price_usd "
            f"FROM read_parquet('{_caminho(base, 'fato_preco_diario')}', hive_partitioning=false) "
            f"WHERE group_id = {GROUP_ID}"
        )
        .to_arrow_table()
        .to_pylist()
    ]
    cambio = {
        linha["data"]: Cambio(
            compra=linha["cotacao_compra"],
            venda=linha["cotacao_venda"],
            taxa_cdi_pct=linha["taxa_cdi_dia"] or 0.0,
        )
        for linha in con.sql(
            f"SELECT data, cotacao_compra, cotacao_venda, taxa_cdi_dia "
            f"FROM read_parquet('{_caminho(base, 'fato_cambio_diario')}', hive_partitioning=false) "
            f"WHERE cotacao_compra IS NOT NULL"
        )
        .to_arrow_table()
        .to_pylist()
    }
    return produtos, precos, cambio
