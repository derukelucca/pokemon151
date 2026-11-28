from datetime import date

from carteira.avaliacao import TAXA_VENDA_PADRAO, Cambio, Precos, avaliar, fator_cdi
from carteira.metricas import calcular
from carteira.montagem import CDI, PRIMEIRO_DIA, Preco, montar_todas
from coleta.config import GROUP_ID

TAXAS_VENDA = (TAXA_VENDA_PADRAO, 0.0)


def calcular_carteiras(
    produtos: dict[int, dict],
    precos: list[tuple[date, int, str, float | None]],
    cambio: dict[date, Cambio],
) -> list[dict]:
    venda = cambio[PRIMEIRO_DIA].venda
    precos_d1 = [
        Preco(pid, acabamento, market)
        for data, pid, acabamento, market in precos
        if data == PRIMEIRO_DIA and market is not None
    ]
    carteiras = montar_todas(produtos, precos_d1, venda)
    serie_precos = Precos(precos)
    dias = sorted(d for d in cambio if d >= PRIMEIRO_DIA)
    fatores = fator_cdi(dias, cambio)

    linhas = []
    for taxa in TAXAS_VENDA:
        pontos_cdi = avaliar(carteiras[CDI], dias, serie_precos, cambio, fatores, taxa)
        for nome, carteira in carteiras.items():
            pontos = avaliar(carteira, dias, serie_precos, cambio, fatores, taxa)
            for metrica in calcular(pontos, pontos_cdi):
                linhas.append(
                    {
                        "data": metrica.data,
                        "group_id": GROUP_ID,
                        "carteira": nome,
                        "valor_brl": metrica.valor_brl,
                        "retorno_acumulado": metrica.retorno_acumulado,
                        "taxa_venda": taxa,
                        "excesso_cdi": metrica.excesso_cdi,
                        "perda_maxima": metrica.perda_maxima,
                        "dias_preco_carregado": metrica.dias_preco_carregado,
                    }
                )
    return linhas
