from datetime import date

import pytest

from carteira.avaliacao import Ponto
from carteira.metricas import calcular

D1 = date(2026, 11, 27)
DIAS = [date(2026, 11, 27 + i) for i in range(4)]


def _serie(valores: list[float], carregados: list[bool] | None = None) -> list[Ponto]:
    carregados = carregados or [False] * len(valores)
    return [Ponto(d, v, c) for d, v, c in zip(DIAS, valores, carregados, strict=True)]


def test_retorno_acumulado_e_excesso_sobre_cdi():
    carteira = _serie([1000.0, 1100.0, 1100.0, 1200.0])
    cdi = _serie([1000.0, 1010.0, 1020.0, 1030.0])
    ultima = calcular(carteira, cdi)[-1]
    assert ultima.retorno_acumulado == pytest.approx(0.2)
    assert ultima.excesso_cdi == pytest.approx(0.2 - 0.03)


def test_perda_maxima_de_uma_queda_conhecida():
    carteira = _serie([1000.0, 1200.0, 900.0, 1100.0])
    cdi = _serie([1000.0] * 4)
    linhas = calcular(carteira, cdi)
    assert linhas[-1].perda_maxima == pytest.approx(1 - 900 / 1200)


def test_perda_maxima_nao_diminui_quando_o_valor_recupera():
    carteira = _serie([1000.0, 800.0, 1500.0, 1500.0])
    cdi = _serie([1000.0] * 4)
    linhas = calcular(carteira, cdi)
    assert linhas[2].perda_maxima == pytest.approx(0.2)
    assert linhas[3].perda_maxima == pytest.approx(0.2)


def test_dias_com_preco_carregado_sao_acumulados():
    carteira = _serie([1000.0] * 4, carregados=[False, True, False, True])
    cdi = _serie([1000.0] * 4)
    assert [linha.dias_preco_carregado for linha in calcular(carteira, cdi)] == [0, 1, 1, 2]


def test_primeiro_dia_sem_queda_tem_perda_zero():
    carteira = _serie([1000.0, 1000.0, 1000.0, 1000.0])
    cdi = _serie([1000.0] * 4)
    assert calcular(carteira, cdi)[0].perda_maxima == 0.0
