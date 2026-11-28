import json
from pathlib import Path

import pytest
import vcr

from coleta.config import GROUP_ID
from coleta.http import ClienteHTTP
from coleta.tcgcsv import buscar_grupos, buscar_precos, buscar_produtos

CASSETE = Path(__file__).parents[1] / "cassettes" / "tcgcsv_colecao_151.yaml"


@pytest.fixture
def cliente():
    c = ClienteHTTP(dormir=lambda _: None)
    yield c
    c.fechar()


@pytest.fixture
def gravador():
    return vcr.VCR(record_mode="none", decode_compressed_response=True)


def test_grupos_gravados_contem_a_colecao_151(cliente, gravador):
    with gravador.use_cassette(str(CASSETE)):
        dados = json.loads(buscar_grupos(cliente))
    grupos = {g["groupId"]: g for g in dados["results"]}
    assert GROUP_ID in grupos
    assert "Scarlet" in grupos[GROUP_ID]["name"]


def test_produtos_gravados_seguem_o_contrato(cliente, gravador):
    with gravador.use_cassette(str(CASSETE)):
        dados = json.loads(buscar_produtos(cliente))
    assert dados["success"] is True
    assert len(dados["results"]) > 0
    assert all("productId" in produto for produto in dados["results"])


def test_precos_gravados_seguem_o_contrato(cliente, gravador):
    with gravador.use_cassette(str(CASSETE)):
        dados = json.loads(buscar_precos(cliente))
    assert dados["success"] is True
    assert all("productId" in preco for preco in dados["results"])
    assert all("marketPrice" in preco for preco in dados["results"])


def test_resposta_vem_do_cassete_sem_chamar_a_rede(cliente, gravador):
    with gravador.use_cassette(str(CASSETE)) as cassete:
        buscar_produtos(cliente)
        assert cassete.play_count == 1
