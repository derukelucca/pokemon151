import pandas as pd

from dashboard.perguntas import (
    Concentracao,
    Indices,
    Placar,
    Raridade,
    RiscoRetorno,
    ValorColecao,
    Variacao,
)


def tabela_variacoes(variacoes: list[Variacao]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "imagem": v.image_url,
                "carta": v.nome,
                "acabamento": v.acabamento,
                "preço inicial (R$)": round(v.preco_inicial_brl, 2),
                "preço atual (R$)": round(v.preco_atual_brl, 2),
                "variação (R$)": v.retorno_brl,
                "efeito carta": v.efeito_carta,
                "efeito câmbio": v.efeito_cambio,
                "efeito cruzado": v.efeito_cruzado,
                "link": v.url,
            }
            for v in variacoes
        ]
    )


def linhas_indices(indices: Indices) -> pd.DataFrame:
    linhas = []
    for dia, selado, carta in zip(indices.datas, indices.selados, indices.cartas, strict=True):
        linhas.append({"data": dia, "série": "média dos selados", "índice": selado})
        linhas.append({"data": dia, "série": "cartas Double Rare ou mais", "índice": carta})
    return pd.DataFrame(linhas)


def linhas_colecoes(series: dict[str, list[ValorColecao]]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"data": p.data, "coleção": nome, "índice": p.indice}
            for nome, pontos in series.items()
            for p in pontos
        ]
    )


def barras_raridade(raridades: list[Raridade]) -> pd.DataFrame:
    return pd.DataFrame(
        [{"coleção": r.nome, "raridade": r.raridade, "valor (R$)": r.valor_brl} for r in raridades]
    )


def tabela_concentracao(concentracoes: list[Concentracao]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "coleção": c.nome,
                "cartas que somam 80%": c.cartas_80,
                "total de cartas": c.total_cartas,
            }
            for c in concentracoes
        ]
    )


def dispersao_risco(riscos: list[RiscoRetorno]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"coleção": r.nome, "risco (volatilidade)": r.volatilidade, "retorno": r.retorno}
            for r in riscos
        ]
    )


def tabela_placar(placar: Placar) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "coleção": linha["colecao"],
                "carteira": linha["carteira"],
                "valor (R$)": round(linha["valor_brl"], 2),
                "retorno": linha["retorno_acumulado"],
                "excesso sobre CDI": linha["excesso_cdi"],
                "perda máxima": linha["perda_maxima"],
                "dias com preço carregado": linha["dias_preco_carregado"],
            }
            for linha in placar.linhas
        ]
    )
