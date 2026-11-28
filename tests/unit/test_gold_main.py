from datetime import date
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

import gold.__main__ as principal
from gold.escrita import SCHEMAS_GOLD, caminho_gold
from silver.escrita import serializar
from silver.modelos import CambioSilver, CdiSilver, ColecaoSilver, PrecoSilver, ProdutoSilver

CHAVE = "raw/x/group_id=23237/data=2026-10-09/arquivo.json"


def _gravar_silver(raiz: Path) -> None:
    registros = {
        "colecao": [
            ColecaoSilver(
                group_id=23237,
                nome="SV: Scarlet & Violet 151",
                sigla="MEW",
                data_lancamento=date(2023, 9, 22),
                responsavel="De Lucca",
            )
        ],
        "produto": [
            ProdutoSilver(
                product_id=1,
                group_id=23237,
                nome="151 Booster Pack",
                tipo_produto="selado",
                raridade=None,
                numero=None,
                image_url=None,
                url=None,
            )
        ],
        "preco_diario": [
            PrecoSilver(
                data=date(2026, 10, 9),
                product_id=1,
                group_id=23237,
                acabamento="Normal",
                market_price=10.0,
                low_price=9.0,
                mid_price=10.0,
                high_price=12.0,
                moeda="USD",
                fonte="tcgplayer",
                chave_raw=CHAVE,
            )
        ],
        "cambio_diario": [
            CambioSilver(
                data=date(2026, 10, 9),
                cotacao_compra=4.99,
                cotacao_venda=5.00,
                data_hora_cotacao="2026-10-09T13:00:00",
                boletim="Fechamento PTAX",
                chave_raw=CHAVE,
            )
        ],
        "cdi_diario": [CdiSilver(data=date(2026, 10, 9), taxa_dia=0.05, chave_raw=CHAVE)],
    }
    for tabela, lista in registros.items():
        for caminho, conteudo in serializar(tabela, lista).items():
            destino = raiz / caminho
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(conteudo)


@pytest.fixture
def sem_s3(monkeypatch):
    for nome in ("S3_ENDPOINT", "S3_ACCESS_KEY", "S3_SECRET_KEY", "S3_REGION", "S3_BUCKET"):
        monkeypatch.delenv(nome, raising=False)


def test_gera_as_seis_tabelas_com_schema_fixo(tmp_path, sem_s3):
    origem, destino = tmp_path / "silver_src", tmp_path / "gold_out"
    _gravar_silver(origem)
    assert principal.main(["--origem", str(origem), "--destino", str(destino)]) == 0
    for tabela, esperado in SCHEMAS_GOLD.items():
        lido = pq.read_table(destino / caminho_gold(tabela))
        assert lido.schema.equals(esperado), tabela


def test_duas_execucoes_geram_arquivos_identicos(tmp_path, sem_s3):
    origem = tmp_path / "silver_src"
    _gravar_silver(origem)
    primeiro, segundo = tmp_path / "um", tmp_path / "dois"
    principal.main(["--origem", str(origem), "--destino", str(primeiro)])
    principal.main(["--origem", str(origem), "--destino", str(segundo)])
    for tabela in SCHEMAS_GOLD:
        assert (primeiro / caminho_gold(tabela)).read_bytes() == (
            segundo / caminho_gold(tabela)
        ).read_bytes()


def test_arquivo_com_schema_errado_nao_derruba_a_gold(tmp_path, sem_s3, caplog):
    origem = tmp_path / "silver_src"
    _gravar_silver(origem)
    ruim = origem / "silver/produto/group_id=24269/produto.parquet"
    ruim.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.table({"x": [1]}), ruim)
    destino = tmp_path / "gold_out"
    assert principal.main(["--origem", str(origem), "--destino", str(destino)]) == 0
    assert (destino / caminho_gold("fato_preco_diario")).exists()


def test_sem_origem_e_sem_s3_sai_com_codigo_2(sem_s3):
    assert principal.main([]) == 2


def test_fato_preco_gravado_com_valores_em_reais(tmp_path, sem_s3):
    origem, destino = tmp_path / "silver_src", tmp_path / "gold_out"
    _gravar_silver(origem)
    principal.main(["--origem", str(origem), "--destino", str(destino)])
    fato = pq.read_table(destino / caminho_gold("fato_preco_diario")).to_pylist()
    assert fato[0]["market_price_brl"] == pytest.approx(50.0)
    assert fato[0]["data_ptax"] == date(2026, 10, 9)
