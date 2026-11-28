import io

import pyarrow as pa
import pyarrow.parquet as pq

from coleta.config import GROUP_ID

SCHEMAS_GOLD: dict[str, pa.Schema] = {
    "dim_colecao": pa.schema(
        [
            ("group_id", pa.int32()),
            ("nome", pa.string()),
            ("sigla", pa.string()),
            ("data_lancamento", pa.date32()),
            ("responsavel", pa.string()),
            ("serie", pa.string()),
        ]
    ),
    "dim_produto": pa.schema(
        [
            ("product_id", pa.int32()),
            ("group_id", pa.int32()),
            ("nome", pa.string()),
            ("tipo_produto", pa.string()),
            ("categoria_selado", pa.string()),
            ("raridade", pa.string()),
            ("numero", pa.string()),
            ("image_url", pa.string()),
            ("url", pa.string()),
        ]
    ),
    "dim_data": pa.schema(
        [
            ("data", pa.date32()),
            ("dia_semana", pa.string()),
            ("semana", pa.int32()),
            ("mes", pa.int32()),
        ]
    ),
    "dim_acabamento": pa.schema([("acabamento", pa.string())]),
    "fato_cambio_diario": pa.schema(
        [
            ("data", pa.date32()),
            ("cotacao_compra", pa.float64()),
            ("cotacao_venda", pa.float64()),
            ("data_ptax", pa.date32()),
            ("taxa_cdi_dia", pa.float64()),
        ]
    ),
    "fato_preco_diario": pa.schema(
        [
            ("data", pa.date32()),
            ("product_id", pa.int32()),
            ("group_id", pa.int32()),
            ("acabamento", pa.string()),
            ("market_price_usd", pa.float64()),
            ("minimo_usd", pa.float64()),
            ("medio_usd", pa.float64()),
            ("maximo_usd", pa.float64()),
            ("cotacao_aplicada", pa.float64()),
            ("data_ptax", pa.date32()),
            ("market_price_brl", pa.float64()),
            ("minimo_brl", pa.float64()),
            ("medio_brl", pa.float64()),
            ("maximo_brl", pa.float64()),
            ("chave_raw", pa.string()),
        ]
    ),
}


def caminho_gold(tabela: str) -> str:
    return f"gold/group_id={GROUP_ID}/{tabela}.parquet"


def serializar_gold(tabelas: dict[str, pa.Table]) -> dict[str, bytes]:
    arquivos = {}
    for nome, tabela in tabelas.items():
        esperado = SCHEMAS_GOLD[nome]
        if not tabela.schema.equals(esperado):
            raise ValueError(f"schema de {nome} mudou: esperado {esperado}, obtido {tabela.schema}")
        saida = io.BytesIO()
        pq.write_table(tabela, saida)
        arquivos[caminho_gold(nome)] = saida.getvalue()
    return arquivos
