from datetime import date
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

from carteira.entrada import ler_gold


def _gravar(base: Path) -> None:
    pasta = base / "gold/group_id=23237"
    pasta.mkdir(parents=True, exist_ok=True)
    pq.write_table(
        pa.table(
            {
                "product_id": pa.array([501, 692939], pa.int32()),
                "group_id": pa.array([23237, 24688], pa.int32()),
                "nome": ["Psyduck - 175/165", "Pitch Black Booster Box"],
                "tipo_produto": ["carta", "selado"],
                "raridade": ["Illustration Rare", None],
            }
        ),
        pasta / "dim_produto.parquet",
    )
    pq.write_table(
        pa.table(
            {
                "data": pa.array([date(2026, 11, 27)] * 2, pa.date32()),
                "product_id": pa.array([501, 692939], pa.int32()),
                "group_id": pa.array([23237, 24688], pa.int32()),
                "acabamento": ["Holofoil", "Normal"],
                "market_price_usd": pa.array([50.29, 168.24], pa.float64()),
            }
        ),
        pasta / "fato_preco_diario.parquet",
    )
    pq.write_table(
        pa.table(
            {
                "data": pa.array([date(2026, 11, 27)], pa.date32()),
                "cotacao_compra": pa.array([5.54], pa.float64()),
                "cotacao_venda": pa.array([5.55], pa.float64()),
                "data_ptax": pa.array([date(2026, 11, 27)], pa.date32()),
                "taxa_cdi_dia": pa.array([0.0], pa.float64()),
            }
        ),
        pasta / "fato_cambio_diario.parquet",
    )


def test_produto_de_outra_colecao_nao_entra_como_se_fosse_da_151(tmp_path: Path):
    _gravar(tmp_path)
    produtos, precos, _ = ler_gold(duckdb.connect(), tmp_path.as_posix())
    assert set(produtos) == {501}
    assert all(pid == 501 for _, pid, _, _ in precos)
