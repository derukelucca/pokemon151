from dataclasses import dataclass, field
from typing import Any

import duckdb

from coleta.config import GROUP_ID


@dataclass
class Dados:
    colecoes: list[dict[str, Any]] = field(default_factory=list)
    produtos: list[dict[str, Any]] = field(default_factory=list)
    precos: list[dict[str, Any]] = field(default_factory=list)
    cambio: list[dict[str, Any]] = field(default_factory=list)
    carteiras: list[dict[str, Any]] = field(default_factory=list)

    @property
    def colecao_principal(self) -> int:
        return GROUP_ID


def _ler(con: duckdb.DuckDBPyConnection, sql: str) -> list[dict[str, Any]]:
    try:
        return con.sql(sql).to_arrow_table().to_pylist()
    except duckdb.Error:
        return []


def ler_dados(con: duckdb.DuckDBPyConnection, gold: str, carteira: str) -> Dados:
    return Dados(
        colecoes=_ler(
            con,
            f"SELECT * FROM read_parquet('{gold}/gold/group_id=*/dim_colecao.parquet', "
            f"hive_partitioning=false)",
        ),
        produtos=_ler(
            con,
            f"SELECT * FROM read_parquet('{gold}/gold/group_id=*/dim_produto.parquet', "
            f"hive_partitioning=false)",
        ),
        precos=_ler(
            con,
            f"SELECT * FROM read_parquet('{gold}/gold/group_id=*/fato_preco_diario.parquet', "
            f"hive_partitioning=false)",
        ),
        cambio=_ler(
            con,
            f"SELECT * FROM read_parquet('{gold}/gold/group_id={GROUP_ID}/"
            f"fato_cambio_diario.parquet', hive_partitioning=false) "
            f"WHERE cotacao_venda IS NOT NULL",
        ),
        carteiras=_ler(
            con,
            f"SELECT * FROM read_parquet('{carteira}/gold_turma/carteira/group_id=*/"
            f"carteira.parquet', hive_partitioning=false)",
        ),
    )
