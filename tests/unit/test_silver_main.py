import json
from pathlib import Path

import boto3
import pyarrow.parquet as pq
import pytest
from moto import mock_aws

import silver.__main__ as principal

FIXTURES = Path(__file__).parents[1] / "fixtures"
BASE = "raw/{fonte}/group_id=23237/data={data}/{arquivo}"
BUCKET = "tcg"


def _montar_raw(raiz: Path, extra_produto: dict | None = None) -> None:
    produtos = (FIXTURES / "tcgcsv_products.json").read_bytes()
    if extra_produto is not None:
        dados = json.loads(produtos)
        dados["results"].append(extra_produto)
        produtos = json.dumps(dados).encode("utf-8")
    arquivos = {
        BASE.format(fonte="tcgplayer", data="2026-11-27", arquivo="groups.json"): (
            FIXTURES / "tcgcsv_groups.json"
        ).read_bytes(),
        BASE.format(fonte="tcgplayer", data="2026-11-27", arquivo="products.json"): produtos,
        BASE.format(fonte="tcgplayer", data="2026-11-27", arquivo="prices.json"): (
            FIXTURES / "tcgcsv_prices.json"
        ).read_bytes(),
        BASE.format(fonte="bcb_ptax", data="2026-11-27", arquivo="cotacao.json"): (
            FIXTURES / "ptax_dia_util.json"
        ).read_bytes(),
        BASE.format(fonte="bcb_cdi", data="2026-11-27", arquivo="cdi.json"): (
            FIXTURES / "cdi_janela.json"
        ).read_bytes(),
        BASE.format(fonte="bcb_ptax", data="2026-11-28", arquivo="cotacao.json"): (
            FIXTURES / "ptax_sabado.json"
        ).read_bytes(),
    }
    for chave, conteudo in arquivos.items():
        destino = raiz / chave
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(conteudo)


@pytest.fixture
def sem_s3(monkeypatch):
    for nome in ("S3_ENDPOINT", "S3_ACCESS_KEY", "S3_SECRET_KEY", "S3_REGION", "S3_BUCKET"):
        monkeypatch.delenv(nome, raising=False)


def test_reconstroi_as_cinco_tabelas_a_partir_de_pasta_local(tmp_path, sem_s3):
    origem, destino = tmp_path / "raw_src", tmp_path / "saida"
    _montar_raw(origem)
    assert principal.main(["--origem", str(origem), "--destino", str(destino)]) == 0

    colecao = pq.read_table(destino / "silver/colecao/group_id=23237/colecao.parquet")
    assert colecao.column("nome").to_pylist() == ["SV: Scarlet & Violet 151"]

    produto = pq.read_table(destino / "silver/produto/group_id=23237/produto.parquet")
    assert produto.num_rows == 230

    precos = destino / "silver/preco_diario/group_id=23237/data=2026-11-27/preco.parquet"
    assert pq.read_table(precos).num_rows == 383

    cambio = pq.read_table(destino / "silver/cambio_diario/group_id=23237/cambio.parquet")
    assert cambio.column("boletim").to_pylist() == ["Fechamento PTAX"] * cambio.num_rows

    cdi = pq.read_table(destino / "silver/cdi_diario/group_id=23237/cdi.parquet")
    assert cdi.num_rows == 4


def test_precos_de_acessorios_ficam_fora(tmp_path, sem_s3):
    origem, destino = tmp_path / "raw_src", tmp_path / "saida"
    _montar_raw(origem)
    principal.main(["--origem", str(origem), "--destino", str(destino)])
    produto = pq.read_table(destino / "silver/produto/group_id=23237/produto.parquet")
    ids = set(produto.column("product_id").to_pylist())
    precos = pq.read_table(
        destino / "silver/preco_diario/group_id=23237/data=2026-11-27/preco.parquet"
    )
    assert set(precos.column("product_id").to_pylist()) <= ids


def test_duas_execucoes_geram_arquivos_identicos(tmp_path, sem_s3):
    origem = tmp_path / "raw_src"
    _montar_raw(origem)
    primeiro, segundo = tmp_path / "um", tmp_path / "dois"
    principal.main(["--origem", str(origem), "--destino", str(primeiro)])
    principal.main(["--origem", str(origem), "--destino", str(segundo)])
    arquivos = sorted(p.relative_to(primeiro) for p in primeiro.rglob("*.parquet"))
    assert arquivos
    for relativo in arquivos:
        assert (primeiro / relativo).read_bytes() == (segundo / relativo).read_bytes()


def test_rejeicao_vai_para_quarentena_com_motivo(tmp_path, sem_s3):
    origem, destino = tmp_path / "raw_src", tmp_path / "saida"
    _montar_raw(origem, extra_produto={"productId": 999, "groupId": 23237, "name": "Brinde"})
    principal.main(["--origem", str(origem), "--destino", str(destino)])
    quarentena = destino / (
        "quarentena/silver/produto/group_id=23237/data=2026-11-27/registros.json"
    )
    registros = json.loads(quarentena.read_text(encoding="utf-8"))
    assert registros[0]["motivo"].startswith("produto sem classificação")
    assert registros[0]["valor"] == "Brinde"


def test_s3_sem_variaveis_sai_com_codigo_2(tmp_path, sem_s3):
    assert principal.main(["--origem", str(tmp_path)]) == 2


def test_reconstroi_a_partir_do_bucket_simulado(tmp_path, monkeypatch):
    monkeypatch.setenv("S3_ENDPOINT", "https://s3.amazonaws.com")
    monkeypatch.setenv("S3_ACCESS_KEY", "teste")
    monkeypatch.setenv("S3_SECRET_KEY", "teste")
    monkeypatch.setenv("S3_REGION", "us-east-1")
    monkeypatch.setenv("S3_BUCKET", BUCKET)
    raiz = tmp_path / "raw_src"
    _montar_raw(raiz)
    with mock_aws():
        s3 = boto3.client(
            "s3",
            region_name="us-east-1",
            aws_access_key_id="teste",
            aws_secret_access_key="teste",
        )
        s3.create_bucket(Bucket=BUCKET)
        for arquivo in raiz.rglob("*.json"):
            chave = arquivo.relative_to(raiz).as_posix()
            s3.put_object(Bucket=BUCKET, Key=chave, Body=arquivo.read_bytes())

        assert principal.main([]) == 0

        chaves = {o["Key"] for o in s3.list_objects_v2(Bucket=BUCKET, Prefix="silver/")["Contents"]}
    assert "silver/colecao/group_id=23237/colecao.parquet" in chaves
    assert "silver/cdi_diario/group_id=23237/cdi.parquet" in chaves
