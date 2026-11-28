from datetime import date
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

from coleta.config import GROUP_ID
from dashboard.dados import ler_dados


def _gravar(caminho: Path, tabela: pa.Table) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(tabela, caminho)


def _gold(base: Path, group_id: int) -> None:
    pasta = base / "gold" / f"group_id={group_id}"
    _gravar(
        pasta / "dim_colecao.parquet",
        pa.table(
            {
                "group_id": pa.array([group_id], pa.int32()),
                "nome": [f"SV: Coleção {group_id}"],
                "sigla": ["TST"],
                "data_lancamento": pa.array([date(2024, 1, 1)], pa.date32()),
                "responsavel": ["Aluno"],
                "serie": ["Scarlet & Violet"],
            }
        ),
    )
    _gravar(
        pasta / "dim_produto.parquet",
        pa.table(
            {
                "product_id": pa.array([group_id * 10], pa.int32()),
                "group_id": pa.array([group_id], pa.int32()),
                "nome": ["Pikachu"],
                "tipo_produto": ["carta"],
                "categoria_selado": [None],
                "raridade": ["Common"],
                "numero": ["025/165"],
                "image_url": [None],
                "url": [None],
            }
        ),
    )
    _gravar(
        pasta / "fato_preco_diario.parquet",
        pa.table(
            {
                "data": pa.array([date(2026, 11, 27)], pa.date32()),
                "product_id": pa.array([group_id * 10], pa.int32()),
                "group_id": pa.array([group_id], pa.int32()),
                "acabamento": ["Normal"],
                "market_price_usd": pa.array([1.0], pa.float64()),
                "minimo_usd": pa.array([1.0], pa.float64()),
                "medio_usd": pa.array([1.0], pa.float64()),
                "maximo_usd": pa.array([1.0], pa.float64()),
                "cotacao_aplicada": pa.array([5.5], pa.float64()),
                "data_ptax": pa.array([date(2026, 11, 27)], pa.date32()),
                "market_price_brl": pa.array([5.5], pa.float64()),
                "minimo_brl": pa.array([5.5], pa.float64()),
                "medio_brl": pa.array([5.5], pa.float64()),
                "maximo_brl": pa.array([5.5], pa.float64()),
                "chave_raw": pa.array(
                    ["raw/tcgplayer/group_id=23237/data=2026-11-27/prices.json"], pa.string()
                ),
            }
        ),
    )
    if group_id == 23237:
        _gravar(
            pasta / "fato_cambio_diario.parquet",
            pa.table(
                {
                    "data": pa.array([date(2026, 11, 27)], pa.date32()),
                    "cotacao_compra": pa.array([5.5], pa.float64()),
                    "cotacao_venda": pa.array([5.5], pa.float64()),
                    "data_ptax": pa.array([date(2026, 11, 27)], pa.date32()),
                    "taxa_cdi_dia": pa.array([0.0], pa.float64()),
                }
            ),
        )


def _carteira(base: Path, group_id: int, nome: str) -> None:
    _gravar(
        base / "gold_turma" / "carteira" / f"group_id={group_id}" / "carteira.parquet",
        pa.table(
            {
                "data": pa.array([date(2026, 11, 27)], pa.date32()),
                "group_id": pa.array([group_id], pa.int32()),
                "carteira": [nome],
                "valor_brl": pa.array([1000.0], pa.float64()),
                "retorno_acumulado": pa.array([0.0], pa.float64()),
                "taxa_venda": pa.array([0.15], pa.float64()),
                "excesso_cdi": pa.array([0.0], pa.float64()),
                "perda_maxima": pa.array([0.0], pa.float64()),
                "dias_preco_carregado": pa.array([0], pa.int32()),
            }
        ),
    )


def test_le_gold_de_todas_as_colecoes(tmp_path: Path):
    _gold(tmp_path / "gold_src", 23237)
    _gold(tmp_path / "gold_src", 24269)
    dados = ler_dados(duckdb.connect(), (tmp_path / "gold_src").as_posix(), tmp_path.as_posix())
    assert {c["group_id"] for c in dados.colecoes} == {23237, 24269}
    assert {p["group_id"] for p in dados.precos} == {23237, 24269}


def test_le_carteiras_de_todos_os_alunos(tmp_path: Path):
    _gold(tmp_path / "gold_src", 23237)
    _carteira(tmp_path / "carteira_src", 23237, "PPP")
    _carteira(tmp_path / "carteira_src", 24269, "cdi")
    dados = ler_dados(
        duckdb.connect(), (tmp_path / "gold_src").as_posix(), (tmp_path / "carteira_src").as_posix()
    )
    assert {c["group_id"] for c in dados.carteiras} == {23237, 24269}


def test_sem_carteiras_devolve_lista_vazia(tmp_path: Path):
    _gold(tmp_path / "gold_src", 23237)
    dados = ler_dados(duckdb.connect(), (tmp_path / "gold_src").as_posix(), tmp_path.as_posix())
    assert dados.carteiras == []
    assert dados.colecao_principal == 23237


def test_produto_nao_herda_grupo_do_caminho(tmp_path: Path):
    pasta = tmp_path / "gold" / "group_id=23237"
    _gravar(
        pasta / "dim_produto.parquet",
        pa.table(
            {
                "product_id": pa.array([1, 2], pa.int32()),
                "group_id": pa.array([23237, 24688], pa.int32()),
                "nome": ["A", "B"],
                "tipo_produto": ["carta", "selado"],
                "categoria_selado": [None, None],
                "raridade": ["Common", None],
                "numero": [None, None],
                "image_url": [None, None],
                "url": [None, None],
            }
        ),
    )
    dados = ler_dados(duckdb.connect(), tmp_path.as_posix(), tmp_path.as_posix())
    assert {p["group_id"] for p in dados.produtos} == {23237, 24688}


def test_cambio_sem_cotacao_antes_da_primeira_ptax_fica_de_fora(tmp_path: Path):
    _gold(tmp_path / "gold_src", 23237)
    _gravar(
        tmp_path / "gold_src" / "gold" / f"group_id={GROUP_ID}" / "fato_cambio_diario.parquet",
        pa.table(
            {
                "data": pa.array([date(2026, 11, 26), date(2026, 11, 27)], pa.date32()),
                "cotacao_compra": pa.array([None, 5.5], pa.float64()),
                "cotacao_venda": pa.array([None, 5.5], pa.float64()),
                "data_ptax": pa.array([None, date(2026, 11, 27)], pa.date32()),
                "taxa_cdi_dia": pa.array([0.0, 0.0], pa.float64()),
            }
        ),
    )
    dados = ler_dados(duckdb.connect(), (tmp_path / "gold_src").as_posix(), tmp_path.as_posix())
    assert [c["data"] for c in dados.cambio] == [date(2026, 11, 27)]
