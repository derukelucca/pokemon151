from pathlib import Path

import duckdb
import pytest

import gold.__main__ as principal
from coleta.config import carregar_s3
from gold.conexao import conectar
from gold.escrita import SCHEMAS_GOLD, caminho_gold

ORIGEM = Path(__file__).parents[2] / "dados_silver"

pytestmark = pytest.mark.integration


@pytest.fixture
def silver_real():
    if not (ORIGEM / "silver").exists():
        pytest.skip("dados_silver ausente: rode `silver --origem ./dados --destino ./dados_silver`")
    return ORIGEM


def test_gold_a_partir_da_silver_real_e_idempotente(silver_real, tmp_path, monkeypatch):
    for nome in ("S3_ENDPOINT", "S3_ACCESS_KEY", "S3_SECRET_KEY", "S3_REGION", "S3_BUCKET"):
        monkeypatch.delenv(nome, raising=False)
    primeiro, segundo = tmp_path / "um", tmp_path / "dois"
    assert principal.main(["--origem", str(silver_real), "--destino", str(primeiro)]) == 0
    assert principal.main(["--origem", str(silver_real), "--destino", str(segundo)]) == 0
    for tabela in SCHEMAS_GOLD:
        assert (primeiro / caminho_gold(tabela)).read_bytes() == (
            segundo / caminho_gold(tabela)
        ).read_bytes()


def test_httpfs_le_a_silver_no_endpoint_da_turma():
    try:
        config = carregar_s3()
    except ValueError:
        pytest.skip("variáveis S3_* ausentes: teste de leitura real pulado")
    con = conectar(config)
    caminho = f"s3://{config.bucket}/silver/colecao/group_id=23237/colecao.parquet"
    linhas = con.sql(f"SELECT count(*) FROM read_parquet('{caminho}')").fetchall()[0][0]
    assert linhas == 1
    assert duckdb.__version__
