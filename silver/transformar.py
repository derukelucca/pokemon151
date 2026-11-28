import json
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ValidationError

from coleta.config import GROUP_ID
from silver.modelos import (
    BOLETIM,
    EXCLUIDOS_NOME,
    FONTE,
    MOEDA,
    RESPONSAVEL,
    CambioSilver,
    CdiSilver,
    ColecaoSilver,
    PrecoSilver,
    ProdutoSilver,
    classificar_produto,
)
from silver.quarentena import Rejeicao

Entrada = tuple[date, str, bytes]


@dataclass
class Resultado:
    tabela: str
    validos: list[BaseModel] = field(default_factory=list)
    rejeitados: list[Rejeicao] = field(default_factory=list)
    excluidos: int = 0
    divergencias: list[str] = field(default_factory=list)


def _registrar(
    resultado: Resultado,
    modelo: type[BaseModel],
    chave: str,
    montar: Callable[[], dict[str, Any]],
) -> None:
    try:
        dados = montar()
    except (KeyError, TypeError, ValueError) as erro:
        resultado.rejeitados.append(
            Rejeicao(resultado.tabela, chave, "raw", None, f"campo ausente ou inválido: {erro}")
        )
        return
    try:
        resultado.validos.append(modelo(**dados))
    except ValidationError as erro:
        primeiro = erro.errors()[0]
        campo = ".".join(str(parte) for parte in primeiro["loc"]) or "registro"
        resultado.rejeitados.append(
            Rejeicao(
                resultado.tabela,
                chave,
                campo,
                str(dados.get(campo)),
                primeiro["msg"],
            )
        )


def _carregar_json(conteudo: bytes, resultado: Resultado, chave: str) -> Any:
    try:
        return json.loads(conteudo)
    except ValueError as erro:
        resultado.rejeitados.append(
            Rejeicao(resultado.tabela, chave, "raw", None, f"raw ilegível: {erro}")
        )
        return None


def _itens(dados: Any, campo: str | None, chave: str, resultado: Resultado) -> list[Any]:
    itens = dados if campo is None else dados.get(campo) if isinstance(dados, dict) else None
    if not isinstance(itens, list):
        resultado.rejeitados.append(
            Rejeicao(resultado.tabela, chave, campo or "raw", None, "estrutura inesperada")
        )
        return []
    return itens


def _extendido(item: dict[str, Any], nome: str) -> str | None:
    for campo in item.get("extendedData", []):
        if campo.get("name") == nome:
            return campo.get("value")
    return None


def transformar_colecao(conteudo: bytes, chave: str) -> Resultado:
    resultado = Resultado("colecao")
    dados = _carregar_json(conteudo, resultado, chave)
    if dados is None:
        return resultado
    grupo = next(
        (g for g in _itens(dados, "results", chave, resultado) if g.get("groupId") == GROUP_ID),
        None,
    )
    if grupo is None:
        resultado.rejeitados.append(
            Rejeicao("colecao", chave, "groupId", str(GROUP_ID), "grupo 23237 ausente")
        )
        return resultado
    _registrar(
        resultado,
        ColecaoSilver,
        chave,
        lambda: {
            "group_id": grupo["groupId"],
            "nome": grupo["name"],
            "sigla": grupo["abbreviation"],
            "data_lancamento": grupo["publishedOn"][:10],
            "responsavel": RESPONSAVEL,
        },
    )
    return resultado


def transformar_produtos(entradas: Iterable[Entrada]) -> Resultado:
    resultado = Resultado("produto")
    for _data, chave, conteudo in sorted(entradas, key=lambda e: e[0]):
        dados = _carregar_json(conteudo, resultado, chave)
        if dados is None:
            continue
        for item in _itens(dados, "results", chave, resultado):
            nome = item.get("name", "")
            tem_numero = _extendido(item, "Number") is not None
            tipo = classificar_produto(nome, tem_numero)
            if tipo is None:
                if any(trecho in nome for trecho in EXCLUIDOS_NOME):
                    resultado.excluidos += 1
                else:
                    resultado.rejeitados.append(
                        Rejeicao(
                            "produto",
                            chave,
                            "tipo_produto",
                            nome,
                            "produto sem classificação: não é carta nem selado da lista",
                        )
                    )
                continue
            _registrar(
                resultado,
                ProdutoSilver,
                chave,
                lambda item=item, tipo=tipo: {
                    "product_id": item["productId"],
                    "group_id": item["groupId"],
                    "nome": item["name"],
                    "tipo_produto": tipo,
                    "raridade": _extendido(item, "Rarity"),
                    "numero": _extendido(item, "Number"),
                    "image_url": item.get("imageUrl"),
                    "url": item.get("url"),
                },
            )
    resultado.validos = list({p.product_id: p for p in resultado.validos}.values())
    return resultado


def transformar_precos(entradas: Iterable[Entrada]) -> Resultado:
    resultado = Resultado("preco_diario")
    for data, chave, conteudo in sorted(entradas, key=lambda e: e[0]):
        dados = _carregar_json(conteudo, resultado, chave)
        if dados is None:
            continue
        for item in _itens(dados, "results", chave, resultado):
            _registrar(
                resultado,
                PrecoSilver,
                chave,
                lambda item=item, data=data, chave=chave: {
                    "data": data,
                    "product_id": item["productId"],
                    "group_id": GROUP_ID,
                    "acabamento": item["subTypeName"],
                    "market_price": item.get("marketPrice"),
                    "low_price": item.get("lowPrice"),
                    "mid_price": item.get("midPrice"),
                    "high_price": item.get("highPrice"),
                    "moeda": MOEDA,
                    "fonte": FONTE,
                    "chave_raw": chave,
                },
            )
    return resultado


def transformar_cambio(entradas: Iterable[Entrada]) -> Resultado:
    resultado = Resultado("cambio_diario")
    for _data, chave, conteudo in sorted(entradas, key=lambda e: e[0]):
        dados = _carregar_json(conteudo, resultado, chave)
        if dados is None:
            continue
        for item in _itens(dados, "value", chave, resultado):
            if item.get("tipoBoletim") != BOLETIM:
                continue
            _registrar(
                resultado,
                CambioSilver,
                chave,
                lambda item=item, chave=chave: {
                    "data": datetime.fromisoformat(item["dataHoraCotacao"]).date(),
                    "cotacao_compra": item["cotacaoCompra"],
                    "cotacao_venda": item["cotacaoVenda"],
                    "data_hora_cotacao": item["dataHoraCotacao"],
                    "boletim": BOLETIM,
                    "chave_raw": chave,
                },
            )
    resultado.validos = list({c.data: c for c in resultado.validos}.values())
    return resultado


def transformar_cdi(entradas: Iterable[Entrada]) -> Resultado:
    resultado = Resultado("cdi_diario")
    for _data, chave, conteudo in sorted(entradas, key=lambda e: e[0]):
        dados = _carregar_json(conteudo, resultado, chave)
        if dados is None:
            continue
        for item in _itens(dados, None, chave, resultado):
            _registrar(
                resultado,
                CdiSilver,
                chave,
                lambda item=item, chave=chave: {
                    "data": datetime.strptime(item["data"], "%d/%m/%Y").date(),
                    "taxa_dia": item["valor"],
                    "chave_raw": chave,
                },
            )
    primeiros: dict[date, CdiSilver] = {}
    for registro in resultado.validos:
        assert isinstance(registro, CdiSilver)
        if registro.data not in primeiros:
            primeiros[registro.data] = registro
        elif primeiros[registro.data].taxa_dia != registro.taxa_dia:
            resultado.divergencias.append(
                f"{registro.data.isoformat()}: {primeiros[registro.data].taxa_dia} "
                f"(mantido) x {registro.taxa_dia} ({registro.chave_raw})"
            )
    resultado.validos = list(primeiros.values())
    return resultado
