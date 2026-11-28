from pathlib import Path

import pyarrow.parquet as pq
import pytest

import silver.__main__ as principal

ORIGEM = Path(__file__).parents[2] / "dados"

pytestmark = pytest.mark.integration


@pytest.fixture
def raw_real():
    if not (ORIGEM / "raw").exists():
        pytest.skip("dados/raw ausente: rode `coleta --destino ./dados` antes")
    return ORIGEM


def test_reconstroi_com_dados_reais_e_e_idempotente(raw_real, tmp_path, monkeypatch):
    for nome in ("S3_ENDPOINT", "S3_ACCESS_KEY", "S3_SECRET_KEY", "S3_REGION", "S3_BUCKET"):
        monkeypatch.delenv(nome, raising=False)
    primeiro, segundo = tmp_path / "um", tmp_path / "dois"
    assert principal.main(["--origem", str(raw_real), "--destino", str(primeiro)]) == 0
    assert principal.main(["--origem", str(raw_real), "--destino", str(segundo)]) == 0
    arquivos = sorted(p.relative_to(primeiro) for p in primeiro.rglob("*.parquet"))
    assert arquivos
    for relativo in arquivos:
        assert (primeiro / relativo).read_bytes() == (segundo / relativo).read_bytes()


def test_produto_real_so_tem_cartas_e_selados(raw_real, tmp_path, monkeypatch):
    for nome in ("S3_ENDPOINT", "S3_ACCESS_KEY", "S3_SECRET_KEY", "S3_REGION", "S3_BUCKET"):
        monkeypatch.delenv(nome, raising=False)
    principal.main(["--origem", str(raw_real), "--destino", str(tmp_path)])
    produto = pq.read_table(tmp_path / "silver/produto/group_id=23237/produto.parquet")
    assert set(produto.column("tipo_produto").to_pylist()) <= {"carta", "selado"}
    nomes = produto.column("nome").to_pylist()
    assert not any(
        trecho in nome for nome in nomes for trecho in ("Case", "Binder", "Poster", "Code Card")
    )


def test_cambio_real_nao_tem_linha_em_fim_de_semana(raw_real, tmp_path, monkeypatch):
    for nome in ("S3_ENDPOINT", "S3_ACCESS_KEY", "S3_SECRET_KEY", "S3_REGION", "S3_BUCKET"):
        monkeypatch.delenv(nome, raising=False)
    principal.main(["--origem", str(raw_real), "--destino", str(tmp_path)])
    cambio = pq.read_table(tmp_path / "silver/cambio_diario/group_id=23237/cambio.parquet")
    datas = {d.isoformat() for d in cambio.column("data").to_pylist()}
    assert "2026-11-28" not in datas
    assert "2026-11-27" in datas
