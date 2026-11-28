from dataclasses import dataclass
from datetime import date

from carteira.avaliacao import Ponto
from carteira.montagem import CAPITAL_BRL


@dataclass(frozen=True)
class Linha:
    data: date
    valor_brl: float
    retorno_acumulado: float
    excesso_cdi: float
    perda_maxima: float
    dias_preco_carregado: int


def calcular(pontos: list[Ponto], pontos_cdi: list[Ponto]) -> list[Linha]:
    retorno_cdi = {p.data: p.valor_brl / CAPITAL_BRL - 1 for p in pontos_cdi}
    linhas = []
    pico = CAPITAL_BRL
    perda_maxima = 0.0
    dias_carregados = 0
    for ponto in pontos:
        pico = max(pico, ponto.valor_brl)
        perda_maxima = max(perda_maxima, 1 - ponto.valor_brl / pico)
        dias_carregados += int(ponto.preco_carregado)
        retorno = ponto.valor_brl / CAPITAL_BRL - 1
        linhas.append(
            Linha(
                data=ponto.data,
                valor_brl=ponto.valor_brl,
                retorno_acumulado=retorno,
                excesso_cdi=retorno - retorno_cdi[ponto.data],
                perda_maxima=perda_maxima,
                dias_preco_carregado=dias_carregados,
            )
        )
    return linhas
