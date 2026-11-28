import io
from collections import defaultdict
from collections.abc import Sequence
from datetime import date

import pyarrow as pa
import pyarrow.parquet as pq
from pydantic import BaseModel

from coleta.config import GROUP_ID

SCHEMAS: dict[str, pa.Schema] = {
    "colecao": pa.schema(
        [
            ("group_id", pa.int32()),
            ("nome", pa.string()),
            ("sigla", pa.string()),
            ("data_lancamento", pa.date32()),
            ("responsavel", pa.string()),
        ]
    ),
    "produto": pa.schema(
        [
            ("product_id", pa.int32()),
            ("group_id", pa.int32()),
            ("nome", pa.string()),
            ("tipo_produto", pa.string()),
            ("raridade", pa.string()),
            ("numero", pa.string()),
            ("image_url", pa.string()),
            ("url", pa.string()),
        ]
    ),
    "preco_diario": pa.schema(
        [
            ("data", pa.date32()),
            ("product_id", pa.int32()),
            ("group_id", pa.int32()),
            ("acabamento", pa.string()),
            ("market_price", pa.float64()),
            ("low_price", pa.float64()),
            ("mid_price", pa.float64()),
            ("high_price", pa.float64()),
            ("moeda", pa.string()),
            ("fonte", pa.string()),
            ("chave_raw", pa.string()),
        ]
    ),
    "cambio_diario": pa.schema(
        [
            ("data", pa.date32()),
            ("cotacao_compra", pa.float64()),
            ("cotacao_venda", pa.float64()),
            ("data_hora_cotacao", pa.timestamp("us")),
            ("boletim", pa.string()),
            ("chave_raw", pa.string()),
        ]
    ),
    "cdi_diario": pa.schema(
        [
            ("data", pa.date32()),
            ("taxa_dia", pa.float64()),
            ("chave_raw", pa.string()),
        ]
    ),
}

CAMINHO_TABELA = {
    "colecao": f"silver/colecao/group_id={GROUP_ID}/colecao.parquet",
    "produto": f"silver/produto/group_id={GROUP_ID}/produto.parquet",
    "cambio_diario": f"silver/cambio_diario/group_id={GROUP_ID}/cambio.parquet",
    "cdi_diario": f"silver/cdi_diario/group_id={GROUP_ID}/cdi.parquet",
}


def _parquet(tabela: str, registros: Sequence[BaseModel]) -> bytes:
    schema = SCHEMAS[tabela]
    linhas = [registro.model_dump() for registro in registros]
    tabela_arrow = pa.Table.from_pylist(linhas, schema=schema)
    saida = io.BytesIO()
    pq.write_table(tabela_arrow, saida)
    return saida.getvalue()


def serializar(tabela: str, registros: Sequence[BaseModel]) -> dict[str, bytes]:
    if tabela == "preco_diario":
        por_dia: dict[date, list[BaseModel]] = defaultdict(list)
        for registro in registros:
            por_dia[registro.data].append(registro)  # type: ignore[attr-defined]
        return {
            f"silver/preco_diario/group_id={GROUP_ID}/data={dia.isoformat()}/preco.parquet": (
                _parquet(tabela, linhas)
            )
            for dia, linhas in sorted(por_dia.items())
        }
    return {CAMINHO_TABELA[tabela]: _parquet(tabela, registros)}
