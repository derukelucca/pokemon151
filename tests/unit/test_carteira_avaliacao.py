from datetime import date

import pytest

from carteira.avaliacao import Cambio, Precos, avaliar, fator_cdi
from carteira.montagem import CAPITAL_BRL, Carteira, Posicao

D1 = date(2026, 11, 27)
SABADO = date(2026, 11, 28)
SEGUNDA = date(2026, 11, 30)


def _cambio(compra: float, taxa: float = 0.0) -> Cambio:
    return Cambio(compra=compra, venda=compra + 0.01, taxa_cdi_pct=taxa)


def test_caixa_nao_rende_em_sabado_e_domingo():
    dias = [D1, date(2026, 11, 28), date(2026, 11, 29), date(2026, 11, 30)]
    cambio = {
        D1: _cambio(5.5),
        date(2026, 11, 28): _cambio(5.5, taxa=0.0),
        date(2026, 11, 29): _cambio(5.5, taxa=0.0),
        date(2026, 11, 30): _cambio(5.5, taxa=0.05),
    }
    fatores = fator_cdi(dias, cambio)
    assert fatores[date(2026, 11, 28)] == 1.0
    assert fatores[date(2026, 11, 29)] == 1.0
    assert fatores[SEGUNDA] == pytest.approx(1 + 0.05 / 100)


def test_juros_compostos_do_cdi():
    dias = [D1, date(2026, 11, 30), date(2026, 12, 1)]
    cambio = {
        D1: _cambio(5.5),
        date(2026, 11, 30): _cambio(5.5, taxa=0.1),
        date(2026, 12, 1): _cambio(5.5, taxa=0.1),
    }
    fatores = fator_cdi(dias, cambio)
    assert fatores[date(2026, 12, 1)] == pytest.approx((1 + 0.001) ** 2)


def test_cdi_avalia_so_o_caixa_com_taxa():
    dias = [D1, date(2026, 11, 30)]
    cambio = {D1: _cambio(5.5), date(2026, 11, 30): _cambio(5.5, taxa=0.1)}
    carteira = Carteira("cdi", caixa_brl=CAPITAL_BRL)
    pontos = avaliar(carteira, dias, Precos([]), cambio, fator_cdi(dias, cambio), 0.15)
    assert pontos[0].valor_brl == pytest.approx(1000.0)
    assert pontos[1].valor_brl == pytest.approx(1000.0 * 1.001)


def test_dolar_vale_a_ptax_de_compra_do_dia():
    dias = [D1, date(2026, 11, 30)]
    cambio = {D1: _cambio(5.5), date(2026, 11, 30): _cambio(5.7)}
    carteira = Carteira("dolar", dolar_usd=100.0)
    pontos = avaliar(carteira, dias, Precos([]), cambio, fator_cdi(dias, cambio), 0.15)
    assert pontos[0].valor_brl == pytest.approx(550.0)
    assert pontos[1].valor_brl == pytest.approx(570.0)


def test_carta_vale_com_taxa_de_venda_e_compra_do_dia():
    dias = [D1]
    cambio = {D1: _cambio(5.5)}
    precos = Precos([(D1, 501, "Holofoil", 10.0)])
    carteira = Carteira(
        "PPP",
        posicoes=[Posicao(501, "Holofoil", 2, 10.0, "Psyduck")],
        caixa_brl=0.0,
    )
    (ponto,) = avaliar(carteira, dias, precos, cambio, fator_cdi(dias, cambio), 0.15)
    assert ponto.valor_brl == pytest.approx(2 * 10.0 * 0.85 * 5.5)
    assert ponto.preco_carregado is False


def test_taxa_de_venda_zero_remove_o_desconto():
    dias = [D1]
    cambio = {D1: _cambio(5.5)}
    precos = Precos([(D1, 501, "Holofoil", 10.0)])
    carteira = Carteira(
        "PPP", posicoes=[Posicao(501, "Holofoil", 2, 10.0, "Psyduck")], caixa_brl=0.0
    )
    (ponto,) = avaliar(carteira, dias, precos, cambio, fator_cdi(dias, cambio), 0.0)
    assert ponto.valor_brl == pytest.approx(2 * 10.0 * 5.5)


def test_preco_ausente_usa_o_ultimo_observado_e_marca_o_dia():
    dias = [D1, SEGUNDA]
    cambio = {D1: _cambio(5.5), SEGUNDA: _cambio(5.5)}
    precos = Precos([(D1, 501, "Holofoil", 10.0)])
    carteira = Carteira(
        "PPP", posicoes=[Posicao(501, "Holofoil", 1, 10.0, "Psyduck")], caixa_brl=0.0
    )
    pontos = avaliar(carteira, dias, precos, cambio, fator_cdi(dias, cambio), 0.15)
    assert pontos[1].valor_brl == pytest.approx(pontos[0].valor_brl)
    assert pontos[1].preco_carregado is True
    assert pontos[0].preco_carregado is False


def test_cambio_de_fim_de_semana_usa_a_ultima_ptax():
    dias = [D1, SABADO]
    cambio = {D1: _cambio(5.5)}
    carteira = Carteira("dolar", dolar_usd=100.0)
    pontos = avaliar(carteira, dias, Precos([]), cambio, fator_cdi(dias, cambio), 0.15)
    assert pontos[1].valor_brl == pytest.approx(550.0)


def test_feriado_sem_cdi_nao_rende_e_o_dia_seguinte_rende():
    feriado = date(2026, 4, 21)
    dias = [date(2026, 4, 20), feriado, date(2026, 4, 22)]
    cambio = {date(2026, 4, 20): _cambio(5.5), date(2026, 4, 22): _cambio(5.5, taxa=0.05)}
    fatores = fator_cdi(dias, cambio)
    assert fatores[feriado] == 1.0
    assert fatores[date(2026, 4, 22)] == pytest.approx(1 + 0.05 / 100)


def test_feriado_sem_ptax_usa_a_cotacao_do_dia_util_anterior():
    feriado = date(2026, 4, 21)
    dias = [date(2026, 4, 20), feriado]
    cambio = {date(2026, 4, 20): _cambio(5.5)}
    carteira = Carteira("dolar", dolar_usd=100.0)
    pontos = avaliar(carteira, dias, Precos([]), cambio, fator_cdi(dias, cambio), 0.15)
    assert pontos[1].valor_brl == pytest.approx(550.0)
