from pathlib import Path

import httpx
import pytest
import respx

from coleta.http import ClienteHTTP
from coleta.tcgcsv import buscar_precos, buscar_produtos, url_precos, url_produtos

FIXTURES = Path(__file__).parents[1] / "fixtures"
URL_PRODUTOS = "https://tcgcsv.com/tcgplayer/3/23237/products"
URL_PRECOS = "https://tcgcsv.com/tcgplayer/3/23237/prices"


@pytest.fixture
def cliente():
    c = ClienteHTTP(dormir=lambda _: None)
    yield c
    c.fechar()


def test_urls_da_colecao_151():
    assert url_produtos() == URL_PRODUTOS
    assert url_precos() == URL_PRECOS


@respx.mock
def test_produtos_devolve_corpo_original(cliente):
    conteudo = (FIXTURES / "tcgcsv_products.json").read_bytes()
    rota = respx.get(URL_PRODUTOS).mock(return_value=httpx.Response(200, content=conteudo))
    assert buscar_produtos(cliente) == conteudo
    assert rota.calls.last.request.headers["user-agent"] == "colecao-151/1.0"


@respx.mock
def test_precos_devolve_corpo_original(cliente):
    conteudo = (FIXTURES / "tcgcsv_prices.json").read_bytes()
    respx.get(URL_PRECOS).mock(return_value=httpx.Response(200, content=conteudo))
    assert buscar_precos(cliente) == conteudo


@respx.mock
def test_falha_persistente_levanta_erro(cliente):
    respx.get(URL_PRODUTOS).mock(return_value=httpx.Response(500))
    with pytest.raises(httpx.HTTPStatusError, match="500"):
        buscar_produtos(cliente)
