import json
import os
from datetime import date

import boto3
import pytest

import coleta.__main__ as principal
from coleta.bcb import buscar_cdi, buscar_ptax
from coleta.config import carregar_s3
from coleta.http import ClienteHTTP
from coleta.keys import chaves_do_dia
from coleta.tcgcsv import buscar_precos, buscar_produtos

pytestmark = pytest.mark.integration

DIA_UTIL = date(2026, 11, 27)
SABADO = date(2026, 11, 28)


@pytest.fixture
def cliente():
    c = ClienteHTTP()
    yield c
    c.fechar()


def test_tcgcsv_produtos_tem_o_contrato_esperado(cliente):
    dados = json.loads(buscar_produtos(cliente))
    assert dados["success"] is True
    assert len(dados["results"]) > 0
    primeiro = dados["results"][0]
    assert {"productId", "name", "imageUrl", "url", "extendedData"} <= primeiro.keys()


def test_tcgcsv_precos_tem_o_contrato_esperado(cliente):
    dados = json.loads(buscar_precos(cliente))
    assert dados["success"] is True
    assert len(dados["results"]) > 0
    primeiro = dados["results"][0]
    assert {"productId", "marketPrice", "lowPrice", "midPrice", "highPrice"} <= primeiro.keys()


def test_ptax_dia_util_tem_boletim_de_fechamento(cliente):
    valores = json.loads(buscar_ptax(cliente, DIA_UTIL))["value"]
    assert len(valores) > 0
    assert "Fechamento PTAX" in {v["tipoBoletim"] for v in valores}


def test_ptax_sabado_vem_vazia(cliente):
    assert json.loads(buscar_ptax(cliente, SABADO))["value"] == []


def test_cdi_janela_traz_taxas_diarias(cliente):
    taxas = json.loads(buscar_cdi(cliente, SABADO))
    assert len(taxas) > 0
    assert {"data", "valor"} <= taxas[0].keys()


def test_chaves_do_dia_seguem_o_contrato():
    chaves = chaves_do_dia(DIA_UTIL)
    assert all(chave.startswith("raw/") and "group_id=23237" in chave for chave in chaves.values())


@pytest.fixture
def bucket_teste():
    nome = os.environ.get("S3_BUCKET_TESTE")
    if not nome:
        pytest.skip("S3_BUCKET_TESTE não definido: o teste nunca grava no bucket tcg")
    return nome


def test_coleta_duas_vezes_no_mesmo_dia_nao_duplica(bucket_teste, monkeypatch):
    monkeypatch.setenv("S3_BUCKET", bucket_teste)
    config = carregar_s3()
    s3 = boto3.client(
        "s3",
        endpoint_url=config.endpoint,
        region_name=config.region,
        aws_access_key_id=config.access_key,
        aws_secret_access_key=config.secret_key,
    )

    assert principal.main(["--data", DIA_UTIL.isoformat()]) == 0
    antes = {
        chave: s3.head_object(Bucket=bucket_teste, Key=chave)["ETag"]
        for chave in chaves_do_dia(DIA_UTIL).values()
    }

    assert principal.main(["--data", DIA_UTIL.isoformat()]) == 0
    depois = {
        chave: s3.head_object(Bucket=bucket_teste, Key=chave)["ETag"]
        for chave in chaves_do_dia(DIA_UTIL).values()
    }

    assert depois == antes
