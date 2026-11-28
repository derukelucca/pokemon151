import bisect
from dataclasses import dataclass
from datetime import date

from carteira.montagem import Carteira

TAXA_VENDA_PADRAO = 0.15


@dataclass(frozen=True)
class Cambio:
    compra: float
    venda: float
    taxa_cdi_pct: float


@dataclass(frozen=True)
class Ponto:
    data: date
    valor_brl: float
    preco_carregado: bool


class Precos:
    def __init__(self, linhas: list[tuple[date, int, str, float | None]]) -> None:
        self._serie: dict[tuple[int, str], list[tuple[date, float | None]]] = {}
        self._exatos: set[tuple[date, int, str]] = set()
        for data, pid, acabamento, market in sorted(linhas, key=lambda linha: linha[0]):
            self._serie.setdefault((pid, acabamento), []).append((data, market))
            self._exatos.add((data, pid, acabamento))

    def no_dia(self, data: date, pid: int, acabamento: str) -> tuple[float | None, bool]:
        serie = self._serie.get((pid, acabamento), [])
        datas = [d for d, _ in serie]
        indice = bisect.bisect_right(datas, data) - 1
        if indice < 0:
            return None, False
        market = serie[indice][1]
        return market, (data, pid, acabamento) in self._exatos


def fator_cdi(dias: list[date], cambio: dict[date, Cambio]) -> dict[date, float]:
    fatores: dict[date, float] = {}
    acumulado = 1.0
    for indice, dia in enumerate(dias):
        if indice > 0:
            taxa = cambio[dia].taxa_cdi_pct if dia in cambio else 0.0
            acumulado *= 1 + taxa / 100
        fatores[dia] = acumulado
    return fatores


def _cambio_do_dia(cambio: dict[date, Cambio], dia: date) -> Cambio:
    if dia in cambio:
        return cambio[dia]
    anteriores = [d for d in cambio if d <= dia]
    return cambio[max(anteriores)]


def avaliar(
    carteira: Carteira,
    dias: list[date],
    precos: Precos,
    cambio: dict[date, Cambio],
    fatores: dict[date, float],
    taxa_venda: float,
) -> list[Ponto]:
    pontos = []
    for dia in dias:
        cambio_dia = _cambio_do_dia(cambio, dia)
        valor = carteira.caixa_brl * fatores[dia]
        valor += carteira.dolar_usd * cambio_dia.compra
        carregado = False
        for posicao in carteira.posicoes:
            market, exato = precos.no_dia(dia, posicao.product_id, posicao.acabamento)
            if market is None:
                market = posicao.market_usd
                exato = False
            carregado = carregado or not exato
            valor += posicao.unidades * market * (1 - taxa_venda) * cambio_dia.compra
        pontos.append(Ponto(dia, valor, carregado))
    return pontos
