import json
from datetime import date
from pathlib import Path

import httpx
import pytest
import respx

from coleta.bcb import (
    URL_CDI,
    URL_PTAX,
    buscar_cdi,
    buscar_ptax,
    data_cdi,
    data_ptax,
    janela_cdi,
)
from coleta.http import ClienteHTTP

FIXTURES = Path(__file__).parents[1] / "fixtures"


@pytest.fixture
def cliente():
    c = ClienteHTTP(dormir=lambda _: None)
    yield c
    c.fechar()


def test_data_ptax_usa_mes_dia_ano():
    assert data_ptax(date(2026, 11, 28)) == "11-28-2026"


def test_data_cdi_usa_dia_mes_ano():
    assert data_cdi(date(2026, 11, 28)) == "28/11/2026"


def test_janela_cdi_cobre_sete_dias_ate_a_data():
    assert janela_cdi(date(2026, 11, 28)) == (date(2026, 11, 21), date(2026, 11, 28))


@respx.mock
def test_ptax_dia_util_devolve_corpo_original(cliente):
    conteudo = (FIXTURES / "ptax_dia_util.json").read_bytes()
    rota = respx.get(URL_PTAX).mock(return_value=httpx.Response(200, content=conteudo))
    assert buscar_ptax(cliente, date(2026, 11, 27)) == conteudo
    assert rota.calls.last.request.url.params["@dataCotacao"] == "'11-27-2026'"


@respx.mock
def test_ptax_sabado_devolve_lista_vazia(cliente):
    conteudo = (FIXTURES / "ptax_sabado.json").read_bytes()
    respx.get(URL_PTAX).mock(return_value=httpx.Response(200, content=conteudo))
    assert json.loads(buscar_ptax(cliente, date(2026, 11, 28)))["value"] == []


@respx.mock
def test_cdi_envia_janela_de_sete_dias(cliente):
    conteudo = (FIXTURES / "cdi_janela.json").read_bytes()
    rota = respx.get(URL_CDI).mock(return_value=httpx.Response(200, content=conteudo))
    assert buscar_cdi(cliente, date(2026, 11, 28)) == conteudo
    params = rota.calls.last.request.url.params
    assert params["dataInicial"] == "21/11/2026"
    assert params["dataFinal"] == "28/11/2026"
    assert params["formato"] == "json"
