from pathlib import Path

import duckdb
import pyarrow.parquet as pq
import pytest

import carteira.__main__ as principal
from carteira.entrada import ler_gold
from carteira.escrita import CAMINHO_CARTEIRA
from carteira.montagem import NOMES_PPP

ORIGEM = Path(__file__).parents[2] / "dados_gold"

pytestmark = pytest.mark.integration


@pytest.fixture
def gold_real():
    if not (ORIGEM / "gold" / "group_id=23237").exists():
        pytest.skip(
            "dados_gold ausente: rode `gold --origem ./dados_silver --destino ./dados_gold`"
        )
    return ORIGEM


@pytest.fixture
def sem_s3(monkeypatch):
    for nome in ("S3_ENDPOINT", "S3_ACCESS_KEY", "S3_SECRET_KEY", "S3_REGION", "S3_BUCKET"):
        monkeypatch.delenv(nome, raising=False)


def test_carteira_real_tem_uma_linha_por_carteira_por_dia_e_taxa(gold_real, tmp_path, sem_s3):
    principal.main(["--origem", str(gold_real), "--destino", str(tmp_path)])
    tabela = pq.read_table(tmp_path / CAMINHO_CARTEIRA).to_pylist()
    dias = {linha["data"] for linha in tabela}
    assert len(tabela) == len(dias) * 5 * 2


def test_ppp_do_primeiro_dia_bate_com_as_cartas_reais(gold_real, tmp_path, sem_s3):
    principal.main(["--origem", str(gold_real), "--destino", str(tmp_path)])
    linhas = pq.read_table(tmp_path / CAMINHO_CARTEIRA).to_pylist()
    primeiro = min(linha["data"] for linha in linhas)
    ppp_sem_taxa = next(
        linha
        for linha in linhas
        if linha["carteira"] == "PPP" and linha["data"] == primeiro and linha["taxa_venda"] == 0.0
    )
    produtos, precos, cambio = ler_gold(duckdb.connect(), gold_real.resolve().as_posix())
    ids_ppp = {
        pid
        for pid, produto in produtos.items()
        if produto["nome"] in NOMES_PPP and produto["raridade"] == "Illustration Rare"
    }
    precos_ppp = [market for data, pid, _, market in precos if data == primeiro and pid in ids_ppp]
    assert len(precos_ppp) == 3
    dia = cambio[primeiro]
    esperado = 1000 - sum(precos_ppp) * dia.venda + sum(precos_ppp) * dia.compra
    assert ppp_sem_taxa["valor_brl"] == pytest.approx(esperado, abs=0.01)


def test_cesta_no_primeiro_dia_nao_tem_dias_carregados(gold_real, tmp_path, sem_s3):
    principal.main(["--origem", str(gold_real), "--destino", str(tmp_path)])
    linhas = pq.read_table(tmp_path / CAMINHO_CARTEIRA).to_pylist()
    primeiro = min(linha["data"] for linha in linhas)
    cesta = next(
        linha
        for linha in linhas
        if linha["carteira"] == "cesta_raras" and linha["data"] == primeiro
    )
    assert cesta["dias_preco_carregado"] == 0


def test_duas_execucoes_geram_arquivos_identicos(gold_real, tmp_path, sem_s3):
    primeiro, segundo = tmp_path / "um", tmp_path / "dois"
    principal.main(["--origem", str(gold_real), "--destino", str(primeiro)])
    principal.main(["--origem", str(gold_real), "--destino", str(segundo)])
    assert (primeiro / CAMINHO_CARTEIRA).read_bytes() == (segundo / CAMINHO_CARTEIRA).read_bytes()
