from datetime import date
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

import carteira.__main__ as principal
from carteira.escrita import CAMINHO_CARTEIRA, SCHEMA_CARTEIRA

D1 = date(2026, 11, 27)
D2 = date(2026, 11, 30)
COMPRA_D1, VENDA_D1 = 5.533, 5.543


def _gravar_gold(base: Path) -> None:
    pasta = base / "gold/group_id=23237"
    pasta.mkdir(parents=True, exist_ok=True)
    produtos = [
        (501, "Psyduck - 175/165", "carta", "Illustration Rare"),
        (502, "Poliwhirl - 176/165", "carta", "Illustration Rare"),
        (503, "Pikachu - 173/165", "carta", "Illustration Rare"),
        (601, "151 Booster Bundle", "selado", None),
    ]
    pq.write_table(
        pa.table(
            {
                "product_id": pa.array([p[0] for p in produtos], pa.int32()),
                "group_id": pa.array([23237] * len(produtos), pa.int32()),
                "nome": [p[1] for p in produtos],
                "tipo_produto": [p[2] for p in produtos],
                "raridade": [p[3] for p in produtos],
            }
        ),
        pasta / "dim_produto.parquet",
    )
    precos = [
        (D1, 501, 50.29),
        (D1, 502, 31.33),
        (D1, 503, 47.96),
        (D1, 601, 160.95),
        (D2, 501, 50.29),
        (D2, 502, 31.33),
        (D2, 503, 47.96),
    ]
    pq.write_table(
        pa.table(
            {
                "data": pa.array([p[0] for p in precos], pa.date32()),
                "product_id": pa.array([p[1] for p in precos], pa.int32()),
                "group_id": pa.array([23237] * len(precos), pa.int32()),
                "acabamento": ["Holofoil"] * 3 + ["Normal"] + ["Holofoil"] * 3,
                "market_price_usd": pa.array([p[2] for p in precos], pa.float64()),
            }
        ),
        pasta / "fato_preco_diario.parquet",
    )
    pq.write_table(
        pa.table(
            {
                "data": pa.array([D1, D2], pa.date32()),
                "cotacao_compra": pa.array([COMPRA_D1, 5.59], pa.float64()),
                "cotacao_venda": pa.array([VENDA_D1, 5.60], pa.float64()),
                "data_ptax": pa.array([D1, D2], pa.date32()),
                "taxa_cdi_dia": pa.array([0.0, 0.05], pa.float64()),
            }
        ),
        pasta / "fato_cambio_diario.parquet",
    )


@pytest.fixture
def sem_s3(monkeypatch):
    for nome in ("S3_ENDPOINT", "S3_ACCESS_KEY", "S3_SECRET_KEY", "S3_REGION", "S3_BUCKET"):
        monkeypatch.delenv(nome, raising=False)


def test_grava_o_contrato_com_uma_linha_por_carteira_por_dia_e_taxa(tmp_path, sem_s3):
    origem, destino = tmp_path / "gold_src", tmp_path / "saida"
    _gravar_gold(origem)
    assert principal.main(["--origem", str(origem), "--destino", str(destino)]) == 0
    tabela = pq.read_table(destino / CAMINHO_CARTEIRA)
    assert tabela.schema.equals(SCHEMA_CARTEIRA)
    assert tabela.num_rows == 2 * 5 * 2


def test_ppp_no_primeiro_dia_desconta_a_taxa_de_venda(tmp_path, sem_s3):
    origem, destino = tmp_path / "gold_src", tmp_path / "saida"
    _gravar_gold(origem)
    principal.main(["--origem", str(origem), "--destino", str(destino)])
    linhas = pq.read_table(destino / CAMINHO_CARTEIRA).to_pylist()
    ppp = next(
        linha
        for linha in linhas
        if linha["carteira"] == "PPP" and linha["data"] == D1 and linha["taxa_venda"] == 0.15
    )
    gasto = (50.29 + 31.33 + 47.96) * VENDA_D1
    esperado = 0.85 * COMPRA_D1 * (50.29 + 31.33 + 47.96) + (1000 - gasto)
    assert ppp["valor_brl"] == pytest.approx(esperado, abs=1e-6)


def test_cdi_rende_so_em_dia_util(tmp_path, sem_s3):
    origem, destino = tmp_path / "gold_src", tmp_path / "saida"
    _gravar_gold(origem)
    principal.main(["--origem", str(origem), "--destino", str(destino)])
    linhas = pq.read_table(destino / CAMINHO_CARTEIRA).to_pylist()
    cdi = [linha for linha in linhas if linha["carteira"] == "cdi" and linha["taxa_venda"] == 0.0]
    cdi.sort(key=lambda linha: linha["data"])
    assert cdi[1]["valor_brl"] == pytest.approx(1000 * 1.0005)


def test_sem_origem_e_sem_s3_sai_com_codigo_2(sem_s3):
    assert principal.main([]) == 2
