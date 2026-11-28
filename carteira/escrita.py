import io

import pyarrow as pa
import pyarrow.parquet as pq

from coleta.config import GROUP_ID

SCHEMA_CARTEIRA = pa.schema(
    [
        ("data", pa.date32()),
        ("group_id", pa.int32()),
        ("carteira", pa.string()),
        ("valor_brl", pa.float64()),
        ("retorno_acumulado", pa.float64()),
        ("taxa_venda", pa.float64()),
        ("excesso_cdi", pa.float64()),
        ("perda_maxima", pa.float64()),
        ("dias_preco_carregado", pa.int32()),
    ]
)
CAMINHO_CARTEIRA = f"gold_turma/carteira/group_id={GROUP_ID}/carteira.parquet"


def serializar_carteira(linhas: list[dict]) -> dict[str, bytes]:
    tabela = pa.Table.from_pylist(linhas, schema=SCHEMA_CARTEIRA)
    saida = io.BytesIO()
    pq.write_table(tabela, saida)
    return {CAMINHO_CARTEIRA: saida.getvalue()}
