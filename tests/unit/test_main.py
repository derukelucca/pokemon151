from pathlib import Path

import boto3
import httpx
import pytest
import respx
from moto import mock_aws

import coleta.__main__ as principal
from coleta.bcb import URL_CDI, URL_PTAX
from coleta.http import ClienteHTTP
from coleta.tcgcsv import url_grupos, url_precos, url_produtos

FIXTURES = Path(__file__).parents[1] / "fixtures"
BUCKET = "tcg"
DATA = "2026-11-27"
PREFIXO = f"raw/%s/group_id=23237/data={DATA}/%s"
CHAVES = {
    "tcgplayer/groups.json": PREFIXO % ("tcgplayer", "groups.json"),
    "tcgplayer/products.json": PREFIXO % ("tcgplayer", "products.json"),
    "tcgplayer/prices.json": PREFIXO % ("tcgplayer", "prices.json"),
    "bcb_ptax/cotacao.json": PREFIXO % ("bcb_ptax", "cotacao.json"),
    "bcb_cdi/cdi.json": PREFIXO % ("bcb_cdi", "cdi.json"),
}


@pytest.fixture
def s3_env(monkeypatch):
    monkeypatch.setenv("S3_ENDPOINT", "https://s3.amazonaws.com")
    monkeypatch.setenv("S3_ACCESS_KEY", "teste")
    monkeypatch.setenv("S3_SECRET_KEY", "teste")
    monkeypatch.setenv("S3_REGION", "us-east-1")
    monkeypatch.setenv("S3_BUCKET", BUCKET)


@pytest.fixture
def s3(s3_env):
    with mock_aws():
        cliente = boto3.client(
            "s3",
            endpoint_url="https://s3.amazonaws.com",
            region_name="us-east-1",
            aws_access_key_id="teste",
            aws_secret_access_key="teste",
        )
        cliente.create_bucket(Bucket=BUCKET)
        yield cliente


@pytest.fixture
def sem_espera(monkeypatch):
    monkeypatch.setattr(principal, "ClienteHTTP", lambda: ClienteHTTP(dormir=lambda _: None))


def _rotas_ok():
    return {
        "grupos": respx.get(url_grupos()).mock(
            return_value=httpx.Response(200, content=(FIXTURES / "tcgcsv_groups.json").read_bytes())
        ),
        "produtos": respx.get(url_produtos()).mock(
            return_value=httpx.Response(
                200, content=(FIXTURES / "tcgcsv_products.json").read_bytes()
            )
        ),
        "precos": respx.get(url_precos()).mock(
            return_value=httpx.Response(200, content=(FIXTURES / "tcgcsv_prices.json").read_bytes())
        ),
        "ptax": respx.get(URL_PTAX).mock(
            return_value=httpx.Response(200, content=(FIXTURES / "ptax_dia_util.json").read_bytes())
        ),
        "cdi": respx.get(URL_CDI).mock(
            return_value=httpx.Response(200, content=(FIXTURES / "cdi_janela.json").read_bytes())
        ),
    }


def _existentes(s3) -> set[str]:
    resposta = s3.list_objects_v2(Bucket=BUCKET, Prefix="raw/")
    return {objeto["Key"] for objeto in resposta.get("Contents", [])}


@respx.mock
def test_primeira_execucao_grava_as_quatro_chaves(s3, sem_espera):
    _rotas_ok()
    assert principal.main(["--data", DATA]) == 0
    assert _existentes(s3) == set(CHAVES.values())


@respx.mock
def test_segunda_execucao_no_mesmo_dia_nao_busca_nada(s3, sem_espera):
    rotas = _rotas_ok()
    principal.main(["--data", DATA])
    chamadas = {nome: rota.call_count for nome, rota in rotas.items()}

    assert principal.main(["--data", DATA]) == 0

    assert {nome: rota.call_count for nome, rota in rotas.items()} == chamadas
    assert _existentes(s3) == set(CHAVES.values())


@respx.mock
def test_falha_em_uma_fonte_nao_para_as_outras(s3, sem_espera):
    rotas = _rotas_ok()
    rotas["ptax"].mock(return_value=httpx.Response(500))

    assert principal.main(["--data", DATA]) == 1

    existentes = _existentes(s3)
    assert CHAVES["bcb_ptax/cotacao.json"] not in existentes
    assert CHAVES["tcgplayer/products.json"] in existentes
    assert CHAVES["tcgplayer/prices.json"] in existentes
    assert CHAVES["bcb_cdi/cdi.json"] in existentes


@respx.mock
def test_falha_seguida_de_sucesso_no_dia_completa_a_serie(s3, sem_espera):
    rotas = _rotas_ok()
    rotas["ptax"].mock(return_value=httpx.Response(500))
    assert principal.main(["--data", DATA]) == 1

    rotas["ptax"].mock(
        return_value=httpx.Response(200, content=(FIXTURES / "ptax_dia_util.json").read_bytes())
    )
    assert principal.main(["--data", DATA]) == 0
    assert _existentes(s3) == set(CHAVES.values())


def test_sem_variaveis_s3_sai_com_codigo_2(monkeypatch):
    for nome in ("S3_ENDPOINT", "S3_ACCESS_KEY", "S3_SECRET_KEY", "S3_REGION", "S3_BUCKET"):
        monkeypatch.delenv(nome, raising=False)
    assert principal.main(["--data", DATA]) == 2


def test_data_invalida_e_rejeitada_pelo_argparse():
    with pytest.raises(SystemExit):
        principal._ler_argumentos(["--data", "28/11/2026"])


@pytest.fixture
def sem_s3(monkeypatch):
    for nome in ("S3_ENDPOINT", "S3_ACCESS_KEY", "S3_SECRET_KEY", "S3_REGION", "S3_BUCKET"):
        monkeypatch.delenv(nome, raising=False)


@respx.mock
def test_destino_grava_no_layout_do_bucket_sem_s3(tmp_path, sem_s3, sem_espera):
    _rotas_ok()
    assert principal.main(["--destino", str(tmp_path), "--data", DATA]) == 0
    for chave in CHAVES.values():
        assert (tmp_path / chave).is_file()
    conteudo = (tmp_path / CHAVES["tcgplayer/products.json"]).read_bytes()
    assert conteudo == (FIXTURES / "tcgcsv_products.json").read_bytes()


@respx.mock
def test_destino_segunda_execucao_nao_busca_nada(tmp_path, sem_s3, sem_espera):
    rotas = _rotas_ok()
    principal.main(["--destino", str(tmp_path), "--data", DATA])
    chamadas = {nome: rota.call_count for nome, rota in rotas.items()}

    assert principal.main(["--destino", str(tmp_path), "--data", DATA]) == 0

    assert {nome: rota.call_count for nome, rota in rotas.items()} == chamadas


@respx.mock
def test_destino_falha_em_uma_fonte_retorna_1(tmp_path, sem_s3, sem_espera):
    rotas = _rotas_ok()
    rotas["cdi"].mock(return_value=httpx.Response(500))

    assert principal.main(["--destino", str(tmp_path), "--data", DATA]) == 1

    assert (tmp_path / CHAVES["tcgplayer/products.json"]).is_file()
    assert not (tmp_path / CHAVES["bcb_cdi/cdi.json"]).exists()
