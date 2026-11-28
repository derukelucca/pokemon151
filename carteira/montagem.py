import math
from dataclasses import dataclass, field
from datetime import date

CAPITAL_BRL = 1000.0
PRIMEIRO_DIA = date(2026, 11, 27)
ORCAMENTO_CESTA_BRL = 100.0
TOP_CESTA = 10
NOMES_PPP = ("Psyduck - 175/165", "Poliwhirl - 176/165", "Pikachu - 173/165")
RARIDADE_PPP = "Illustration Rare"

SELADO = "selado"
CESTA = "cesta_raras"
PPP = "PPP"
DOLAR = "dolar"
CDI = "cdi"
CARTEIRAS = (SELADO, CESTA, PPP, DOLAR, CDI)


@dataclass(frozen=True)
class Posicao:
    product_id: int
    acabamento: str
    unidades: int
    market_usd: float
    nome: str


@dataclass
class Carteira:
    nome: str
    posicoes: list[Posicao] = field(default_factory=list)
    caixa_brl: float = 0.0
    dolar_usd: float = 0.0


@dataclass(frozen=True)
class Preco:
    product_id: int
    acabamento: str
    market_usd: float


def melhores_precos(linhas: list[Preco]) -> dict[int, Preco]:
    melhor: dict[int, Preco] = {}
    for linha in linhas:
        if linha.market_usd is None:
            continue
        atual = melhor.get(linha.product_id)
        if atual is None or linha.market_usd > atual.market_usd:
            melhor[linha.product_id] = linha
    return melhor


def _custo_brl(market_usd: float, venda: float) -> float:
    return market_usd * venda


def montar_ppp(produtos: dict[int, dict], melhores: dict[int, Preco], venda: float) -> Carteira:
    posicoes = []
    for nome in NOMES_PPP:
        achado = [
            pid
            for pid, produto in produtos.items()
            if produto["nome"] == nome and produto["raridade"] == RARIDADE_PPP
        ]
        if len(achado) != 1:
            raise ValueError(f"carta {nome} ({RARIDADE_PPP}) não encontrada de forma única")
        preco = melhores.get(achado[0])
        if preco is None:
            raise ValueError(f"carta {nome} sem preço no primeiro dia")
        posicoes.append(Posicao(achado[0], preco.acabamento, 1, preco.market_usd, nome))
    gasto = sum(_custo_brl(p.market_usd, venda) for p in posicoes)
    return Carteira(PPP, posicoes, caixa_brl=CAPITAL_BRL - gasto)


def montar_selado(produtos: dict[int, dict], melhores: dict[int, Preco], venda: float) -> Carteira:
    candidatos = []
    for pid, preco in melhores.items():
        produto = produtos.get(pid)
        if produto is None or produto["tipo_produto"] != "selado":
            continue
        custo = _custo_brl(preco.market_usd, venda)
        unidades = math.floor(CAPITAL_BRL / custo)
        if unidades >= 1:
            candidatos.append((preco.market_usd, pid, preco, unidades, produto["nome"]))
    if not candidatos:
        return Carteira(SELADO, caixa_brl=CAPITAL_BRL)
    _, pid, preco, unidades, nome = max(candidatos, key=lambda c: (c[0], -c[1]))
    gasto = unidades * _custo_brl(preco.market_usd, venda)
    posicao = Posicao(pid, preco.acabamento, unidades, preco.market_usd, nome)
    return Carteira(SELADO, [posicao], caixa_brl=CAPITAL_BRL - gasto)


def montar_cesta(produtos: dict[int, dict], melhores: dict[int, Preco], venda: float) -> Carteira:
    cartas = [
        (preco.market_usd, pid, preco)
        for pid, preco in melhores.items()
        if produtos.get(pid, {}).get("tipo_produto") == "carta"
    ]
    cartas.sort(key=lambda c: (-c[0], c[1]))
    posicoes = []
    gasto = 0.0
    for market, pid, preco in cartas[:TOP_CESTA]:
        unidades = math.floor(ORCAMENTO_CESTA_BRL / _custo_brl(market, venda))
        if unidades < 1:
            continue
        posicoes.append(Posicao(pid, preco.acabamento, unidades, market, produtos[pid]["nome"]))
        gasto += unidades * _custo_brl(market, venda)
    return Carteira(CESTA, posicoes, caixa_brl=CAPITAL_BRL - gasto)


def montar_dolar(venda: float) -> Carteira:
    return Carteira(DOLAR, dolar_usd=CAPITAL_BRL / venda)


def montar_cdi() -> Carteira:
    return Carteira(CDI, caixa_brl=CAPITAL_BRL)


def montar_todas(
    produtos: dict[int, dict], precos_d1: list[Preco], venda: float
) -> dict[str, Carteira]:
    melhores = melhores_precos(precos_d1)
    return {
        SELADO: montar_selado(produtos, melhores, venda),
        CESTA: montar_cesta(produtos, melhores, venda),
        PPP: montar_ppp(produtos, melhores, venda),
        DOLAR: montar_dolar(venda),
        CDI: montar_cdi(),
    }
