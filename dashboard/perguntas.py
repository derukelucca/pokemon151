import itertools
import math
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from typing import Any

from coleta.config import GROUP_ID
from dashboard.dados import Dados

MINIMO_USD_PERGUNTA_1 = 1.0
MINIMO_USD_PERGUNTA_5 = 5.0
ORDEM_RARIDADE_CARTA = (
    "Double Rare",
    "Ultra Rare",
    "Illustration Rare",
    "Special Illustration Rare",
    "Hyper Rare",
)
LIMITE_CONCENTRACAO = 0.8


def _produtos(dados: Dados) -> dict[tuple[int, int], dict[str, Any]]:
    return {(p["product_id"], p["group_id"]): p for p in dados.produtos}


def _cartas_validas(dados: Dados) -> dict[tuple[int, int], dict[str, Any]]:
    return {
        chave: produto
        for chave, produto in _produtos(dados).items()
        if produto["tipo_produto"] == "carta" and produto["raridade"] != "Code Card"
    }


def _precos_por_serie(
    dados: Dados, grupo: int | None = None
) -> dict[tuple[int, int, str], list[dict[str, Any]]]:
    series: dict[tuple[int, int, str], list[dict[str, Any]]] = defaultdict(list)
    for linha in dados.precos:
        if grupo is not None and linha["group_id"] != grupo:
            continue
        series[(linha["product_id"], linha["group_id"], linha["acabamento"])].append(linha)
    for linhas in series.values():
        linhas.sort(key=lambda linha: linha["data"])
    return series


def _ultimo_dia(dados: Dados, grupo: int) -> date | None:
    datas = [linha["data"] for linha in dados.precos if linha["group_id"] == grupo]
    return max(datas) if datas else None


@dataclass(frozen=True)
class Variacao:
    nome: str
    acabamento: str
    url: str | None
    image_url: str | None
    preco_inicial_brl: float
    preco_atual_brl: float
    retorno_brl: float
    efeito_carta: float
    efeito_cambio: float
    efeito_cruzado: float


def pergunta1(dados: Dados) -> dict[str, list[Variacao]]:
    cartas = _cartas_validas(dados)
    variacoes = []
    for (pid, gid, acabamento), linhas in _precos_por_serie(dados, GROUP_ID).items():
        if (pid, gid) not in cartas or len(linhas) < 2:
            continue
        inicio, fim = linhas[0], linhas[-1]
        if None in (inicio["market_price_usd"], fim["market_price_usd"]):
            continue
        if inicio["market_price_usd"] < MINIMO_USD_PERGUNTA_1:
            continue
        if None in (inicio["market_price_brl"], fim["market_price_brl"]):
            continue
        r_usd = fim["market_price_usd"] / inicio["market_price_usd"] - 1
        r_cambio = fim["cotacao_aplicada"] / inicio["cotacao_aplicada"] - 1
        r_brl = fim["market_price_brl"] / inicio["market_price_brl"] - 1
        cruzado = r_usd * r_cambio
        produto = cartas[(pid, gid)]
        variacoes.append(
            Variacao(
                nome=produto["nome"],
                acabamento=acabamento,
                url=produto.get("url"),
                image_url=produto.get("image_url"),
                preco_inicial_brl=inicio["market_price_brl"],
                preco_atual_brl=fim["market_price_brl"],
                retorno_brl=r_brl,
                efeito_carta=r_usd,
                efeito_cambio=r_cambio,
                efeito_cruzado=cruzado,
            )
        )
    altas = sorted((v for v in variacoes if v.retorno_brl >= 0), key=lambda v: -v.retorno_brl)
    quedas = sorted((v for v in variacoes if v.retorno_brl < 0), key=lambda v: v.retorno_brl)
    return {"quedas": quedas[:10], "altas": altas[:10]}


@dataclass(frozen=True)
class Indices:
    datas: list[date]
    selados: list[float]
    cartas: list[float]


def _indice(valores: list[float]) -> list[float]:
    base = valores[0]
    return [v / base * 100 for v in valores]


def pergunta2(dados: Dados) -> Indices:
    produtos = _produtos(dados)
    series = _precos_por_serie(dados, GROUP_ID)
    if not any(series.values()):
        return Indices(datas=[], selados=[], cartas=[])
    primeiro = min(linha["data"] for linhas in series.values() for linha in linhas)

    def tipo(pid: int, gid: int) -> dict[str, Any] | None:
        return produtos.get((pid, gid))

    def raridade_alta(produto: dict[str, Any]) -> bool:
        return produto["raridade"] in ORDEM_RARIDADE_CARTA

    selados_base = {
        (pid, gid, a)
        for (pid, gid, a), linhas in series.items()
        if tipo(pid, gid)
        and tipo(pid, gid)["tipo_produto"] == "selado"
        and any(l["data"] == primeiro and l["market_price_brl"] is not None for l in linhas)
    }
    cartas_base = {
        (pid, gid, a)
        for (pid, gid, a), linhas in series.items()
        if tipo(pid, gid)
        and tipo(pid, gid)["tipo_produto"] == "carta"
        and raridade_alta(tipo(pid, gid))
        and any(l["data"] == primeiro and l["market_price_brl"] is not None for l in linhas)
    }
    datas = sorted({linha["data"] for linhas in series.values() for linha in linhas})
    media_selados, soma_cartas = [], []
    for dia in datas:
        valores_selados = [
            linha["market_price_brl"]
            for chave in selados_base
            for linha in series[chave]
            if linha["data"] == dia and linha["market_price_brl"] is not None
        ]
        valores_cartas = [
            linha["market_price_brl"]
            for chave in cartas_base
            for linha in series[chave]
            if linha["data"] == dia and linha["market_price_brl"] is not None
        ]
        media_selados.append(
            sum(valores_selados) / len(valores_selados) if valores_selados else math.nan
        )
        soma_cartas.append(sum(valores_cartas) if valores_cartas else math.nan)
    return Indices(datas, _indice(media_selados), _indice(soma_cartas))


@dataclass(frozen=True)
class ValorColecao:
    group_id: int
    nome: str
    data: date
    indice: float


def pergunta3(dados: Dados) -> dict[str, list[ValorColecao]]:
    nomes = {c["group_id"]: c["nome"] for c in dados.colecoes}
    cartas = _cartas_validas(dados)
    por_colecao: dict[int, dict[date, float]] = defaultdict(lambda: defaultdict(float))
    for linha in dados.precos:
        gid = linha["group_id"]
        if (linha["product_id"], gid) not in cartas or linha["market_price_brl"] is None:
            continue
        por_colecao[gid][linha["data"]] += linha["market_price_brl"]
    resultado: dict[str, list[ValorColecao]] = {}
    for gid, valores in por_colecao.items():
        datas = sorted(valores)
        base = valores[datas[0]]
        resultado[nomes.get(gid, str(gid))] = [
            ValorColecao(gid, nomes.get(gid, str(gid)), d, valores[d] / base * 100) for d in datas
        ]
    cambio = sorted(dados.cambio, key=lambda c: c["data"])
    if cambio:
        base_fx = cambio[0]["cotacao_venda"]
        resultado["PTAX (venda)"] = [
            ValorColecao(0, "PTAX (venda)", c["data"], c["cotacao_venda"] / base_fx * 100)
            for c in cambio
        ]
    return resultado


@dataclass(frozen=True)
class Raridade:
    group_id: int
    nome: str
    raridade: str
    valor_brl: float
    participacao: float


@dataclass(frozen=True)
class Concentracao:
    group_id: int
    nome: str
    cartas_80: int
    total_cartas: int


def pergunta4(dados: Dados) -> tuple[list[Raridade], list[Concentracao]]:
    nomes = {c["group_id"]: c["nome"] for c in dados.colecoes}
    cartas = _cartas_validas(dados)
    grupos = {linha["group_id"] for linha in dados.precos}
    raridades, concentracoes = [], []
    for gid in sorted(grupos):
        dia = _ultimo_dia(dados, gid)
        if dia is None:
            continue
        valores: dict[int, float] = {}
        for linha in dados.precos:
            if linha["group_id"] != gid or linha["data"] != dia:
                continue
            if (linha["product_id"], gid) not in cartas or linha["market_price_brl"] is None:
                continue
            valores[linha["product_id"]] = (
                valores.get(linha["product_id"], 0.0) + linha["market_price_brl"]
            )
        total = sum(valores.values())
        if total <= 0:
            continue
        por_raridade: dict[str, float] = defaultdict(float)
        for pid, valor in valores.items():
            por_raridade[cartas[(pid, gid)]["raridade"]] += valor
        for rar, valor in sorted(por_raridade.items(), key=lambda item: -item[1]):
            raridades.append(Raridade(gid, nomes.get(gid, str(gid)), rar, valor, valor / total))
        acumulado, cartas_80 = 0.0, 0
        for valor in sorted(valores.values(), reverse=True):
            acumulado += valor
            cartas_80 += 1
            if acumulado / total >= LIMITE_CONCENTRACAO:
                break
        concentracoes.append(Concentracao(gid, nomes.get(gid, str(gid)), cartas_80, len(valores)))
    return raridades, concentracoes


@dataclass(frozen=True)
class RiscoRetorno:
    group_id: int
    nome: str
    retorno: float
    volatilidade: float


def pergunta5(dados: Dados) -> list[RiscoRetorno]:
    nomes = {c["group_id"]: c["nome"] for c in dados.colecoes}
    cartas = _cartas_validas(dados)
    resultado = []
    for (pid, gid, _), linhas in _precos_por_serie(dados).items():
        if (pid, gid) not in cartas:
            continue
        brl = [l["market_price_brl"] for l in linhas if l["market_price_brl"] is not None]
        usd0 = linhas[0]["market_price_usd"]
        if len(brl) < 3 or usd0 is None or usd0 < MINIMO_USD_PERGUNTA_5:
            continue
        retornos = [b / a - 1 for a, b in itertools.pairwise(brl) if a > 0]
        media = sum(retornos) / len(retornos)
        volatilidade = math.sqrt(sum((r - media) ** 2 for r in retornos) / len(retornos))
        resultado.append(
            RiscoRetorno(gid, nomes.get(gid, str(gid)), brl[-1] / brl[0] - 1, volatilidade)
        )
    return resultado


@dataclass(frozen=True)
class Placar:
    linhas: list[dict[str, Any]]
    selado_ganhou_cdi: int
    total_colecoes: int
    cesta_ganhou_dolar: int
    menor_perda: dict[str, Any] | None


def placar(dados: Dados, taxa_venda: float = 0.15) -> Placar:
    nomes = {c["group_id"]: c["nome"] for c in dados.colecoes}
    ultimas: dict[tuple[int, str], dict[str, Any]] = {}
    for linha in dados.carteiras:
        if linha["taxa_venda"] != taxa_venda:
            continue
        chave = (linha["group_id"], linha["carteira"])
        if chave not in ultimas or linha["data"] > ultimas[chave]["data"]:
            ultimas[chave] = linha
    linhas = [
        {**linha, "colecao": nomes.get(linha["group_id"], str(linha["group_id"]))}
        for linha in ultimas.values()
    ]
    colecoes = {linha["group_id"] for linha in linhas}

    def retorno(gid: int, carteira: str) -> float | None:
        linha = ultimas.get((gid, carteira))
        return linha["retorno_acumulado"] if linha else None

    selado_cdi = [
        gid
        for gid in colecoes
        if retorno(gid, "selado") is not None
        and retorno(gid, "cdi") is not None
        and retorno(gid, "selado") > retorno(gid, "cdi")
    ]
    cesta_dolar = [
        gid
        for gid in colecoes
        if retorno(gid, "cesta_raras") is not None
        and retorno(gid, "dolar") is not None
        and retorno(gid, "cesta_raras") > retorno(gid, "dolar")
    ]
    menor = min(linhas, key=lambda linha: linha["perda_maxima"], default=None)
    return Placar(linhas, len(selado_cdi), len(colecoes), len(cesta_dolar), menor)


@dataclass(frozen=True)
class CaminhoBruto:
    data: date
    linhas: list[dict[str, Any]]


def caminho_bruto(dados: Dados) -> CaminhoBruto | None:
    ultimo = _ultimo_dia(dados, GROUP_ID)
    if ultimo is None:
        return None
    produtos = _produtos(dados)
    linhas = []
    for linha in dados.precos:
        if linha["group_id"] != GROUP_ID or linha["data"] != ultimo:
            continue
        produto = produtos.get((linha["product_id"], linha["group_id"]), {})
        linhas.append(
            {
                "produto": produto.get("nome", str(linha["product_id"])),
                "acabamento": linha["acabamento"],
                "preço (US$)": linha["market_price_usd"],
                "arquivo bruto": linha["chave_raw"],
            }
        )
    linhas.sort(key=lambda linha: (linha["produto"], linha["acabamento"]))
    return CaminhoBruto(data=ultimo, linhas=linhas)
