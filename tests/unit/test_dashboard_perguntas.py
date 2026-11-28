from datetime import date

import pytest

from dashboard.dados import Dados
from dashboard.perguntas import (
    caminho_bruto,
    pergunta1,
    pergunta2,
    pergunta3,
    pergunta4,
    pergunta5,
    placar,
)

D0, D1 = date(2026, 11, 27), date(2026, 11, 30)


def _produto(pid, gid, nome, tipo="carta", raridade="Rare", url="https://tcgplayer/x"):
    return {
        "product_id": pid,
        "group_id": gid,
        "nome": nome,
        "tipo_produto": tipo,
        "categoria_selado": None,
        "raridade": raridade,
        "numero": None,
        "image_url": "https://img/x",
        "url": url,
    }


def _preco(dia, pid, gid, usd, cambio, acabamento="Normal"):
    brl = None if usd is None else usd * cambio
    return {
        "data": dia,
        "product_id": pid,
        "group_id": gid,
        "acabamento": acabamento,
        "market_price_usd": usd,
        "cotacao_aplicada": cambio,
        "data_ptax": dia,
        "market_price_brl": brl,
    }


def _dados(produtos, precos, cambio=None, colecoes=None, carteiras=None):
    return Dados(
        colecoes=colecoes or [{"group_id": 23237, "nome": "SV: Scarlet & Violet 151"}],
        produtos=produtos,
        precos=precos,
        cambio=cambio or [],
        carteiras=carteiras or [],
    )


def test_pergunta1_decomposicao_fecha_e_respeita_minimo_em_dolar():
    produtos = [
        _produto(1, 23237, "Pikachu - 025/165"),
        _produto(2, 23237, "Baratinha - 001/165"),
        _produto(3, 23237, "Code Card - 151", raridade="Code Card"),
    ]
    precos = [
        _preco(D0, 1, 23237, 10.0, 5.0),
        _preco(D1, 1, 23237, 12.0, 5.5),
        _preco(D0, 2, 23237, 0.5, 5.0),
        _preco(D1, 2, 23237, 2.0, 5.5),
        _preco(D0, 3, 23237, 10.0, 5.0),
        _preco(D1, 3, 23237, 20.0, 5.5),
    ]
    resultado = pergunta1(_dados(produtos, precos))
    assert [v.nome for v in resultado["altas"]] == ["Pikachu - 025/165"]
    assert resultado["quedas"] == []
    v = resultado["altas"][0]
    assert (1 + v.retorno_brl) == pytest.approx(
        (1 + v.efeito_carta) * (1 + v.efeito_cambio), abs=1e-9
    )
    assert v.efeito_cruzado == pytest.approx(v.efeito_carta * v.efeito_cambio)


def test_pergunta1_sem_dois_dias_fica_vazia():
    produtos = [_produto(1, 23237, "Pikachu")]
    precos = [_preco(D0, 1, 23237, 10.0, 5.0)]
    resultado = pergunta1(_dados(produtos, precos))
    assert resultado == {"quedas": [], "altas": []}


def test_pergunta1_preco_ausente_nao_vira_zero():
    produtos = [_produto(1, 23237, "Pikachu")]
    precos = [_preco(D0, 1, 23237, 10.0, 5.0), _preco(D1, 1, 23237, None, 5.5)]
    resultado = pergunta1(_dados(produtos, precos))
    assert resultado == {"quedas": [], "altas": []}


def test_pergunta2_indices_comecam_em_100():
    produtos = [
        _produto(1, 23237, "Booster", tipo="selado", raridade=None),
        _produto(2, 23237, "Charizard ex", raridade="Double Rare"),
        _produto(3, 23237, "Comum", raridade="Common"),
    ]
    precos = [
        _preco(D0, 1, 23237, 100.0, 5.0),
        _preco(D1, 1, 23237, 110.0, 5.0),
        _preco(D0, 2, 23237, 40.0, 5.0),
        _preco(D1, 2, 23237, 50.0, 5.0),
        _preco(D0, 3, 23237, 1.0, 5.0),
    ]
    indices = pergunta2(_dados(produtos, precos))
    assert indices.selados[0] == pytest.approx(100.0)
    assert indices.cartas[0] == pytest.approx(100.0)
    assert indices.selados[-1] == pytest.approx(110.0)
    assert indices.cartas[-1] == pytest.approx(125.0)


def test_pergunta3_cada_colecao_comeca_em_100_e_inclui_ptax():
    colecoes = [
        {"group_id": 23237, "nome": "SV 151"},
        {"group_id": 24380, "nome": "ME01"},
    ]
    produtos = [_produto(1, 23237, "A"), _produto(2, 24380, "B")]
    precos = [
        _preco(D0, 1, 23237, 10.0, 5.0),
        _preco(D1, 1, 23237, 12.0, 5.0),
        _preco(D0, 2, 24380, 20.0, 5.0),
        _preco(D1, 2, 24380, 15.0, 5.0),
    ]
    cambio = [
        {"data": D0, "cotacao_venda": 5.0},
        {"data": D1, "cotacao_venda": 5.5},
    ]
    series = pergunta3(_dados(produtos, precos, cambio, colecoes))
    assert series["SV 151"][0].indice == pytest.approx(100.0)
    assert series["SV 151"][-1].indice == pytest.approx(120.0)
    assert series["ME01"][-1].indice == pytest.approx(75.0)
    assert series["PTAX (venda)"][-1].indice == pytest.approx(110.0)


def test_pergunta4_participacao_soma_100_e_cartas_80():
    produtos = [
        _produto(1, 23237, "Caro", raridade="Illustration Rare"),
        _produto(2, 23237, "Medio", raridade="Rare"),
        _produto(3, 23237, "Barato", raridade="Common"),
    ]
    precos = [
        _preco(D1, 1, 23237, 80.0, 5.0),
        _preco(D1, 2, 23237, 15.0, 5.0),
        _preco(D1, 3, 23237, 5.0, 5.0),
    ]
    raridades, concentracoes = pergunta4(_dados(produtos, precos))
    assert sum(r.participacao for r in raridades) == pytest.approx(1.0)
    (conc,) = concentracoes
    assert conc.cartas_80 == 1
    assert conc.total_cartas == 3


def test_pergunta5_usa_so_cartas_de_pelo_menos_5_dolares_e_tres_dias():
    dias = [date(2026, 11, d) for d in (27, 28, 30)]
    produtos = [_produto(1, 23237, "Caro"), _produto(2, 23237, "Barato")]
    precos = []
    for dia, usd in zip(dias, [10.0, 12.0, 11.0], strict=True):
        precos.append(_preco(dia, 1, 23237, usd, 5.0))
    for dia, usd in zip(dias, [1.0, 2.0, 3.0], strict=True):
        precos.append(_preco(dia, 2, 23237, usd, 5.0))
    resultado = pergunta5(_dados(produtos, precos))
    assert [r.nome for r in []] == []
    assert len(resultado) == 1
    assert resultado[0].retorno == pytest.approx(0.1)
    assert resultado[0].volatilidade > 0


def test_placar_compara_selado_com_cdi_e_cesta_com_dolar():
    carteiras = []
    dados_por = {
        ("selado", 23237): 0.05,
        ("cdi", 23237): 0.01,
        ("cesta_raras", 23237): 0.00,
        ("dolar", 23237): 0.02,
    }
    for (nome, gid), retorno in dados_por.items():
        carteiras.append(
            {
                "data": D1,
                "group_id": gid,
                "carteira": nome,
                "retorno_acumulado": retorno,
                "perda_maxima": 0.1,
                "taxa_venda": 0.15,
                "excesso_cdi": 0.0,
                "dias_preco_carregado": 0,
                "valor_brl": 1000.0,
            }
        )
    resultado = placar(_dados([], [], carteiras=carteiras))
    assert resultado.selado_ganhou_cdi == 1
    assert resultado.cesta_ganhou_dolar == 0
    assert resultado.total_colecoes == 1


def test_placar_aponta_a_carteira_de_menor_perda():
    carteiras = [
        {
            "data": D1,
            "group_id": 23237,
            "carteira": "PPP",
            "retorno_acumulado": 0.0,
            "perda_maxima": 0.3,
            "taxa_venda": 0.15,
            "excesso_cdi": 0.0,
            "dias_preco_carregado": 0,
            "valor_brl": 1000.0,
        },
        {
            "data": D1,
            "group_id": 23237,
            "carteira": "dolar",
            "retorno_acumulado": 0.0,
            "perda_maxima": 0.01,
            "taxa_venda": 0.15,
            "excesso_cdi": 0.0,
            "dias_preco_carregado": 0,
            "valor_brl": 1000.0,
        },
    ]
    resultado = placar(_dados([], [], carteiras=carteiras))
    assert resultado.menor_perda["carteira"] == "dolar"


def test_pergunta1_separa_altas_de_quedas():
    produtos = [_produto(1, 23237, "Sobe"), _produto(2, 23237, "Cai")]
    precos = [
        _preco(D0, 1, 23237, 10.0, 5.0),
        _preco(D1, 1, 23237, 12.0, 5.0),
        _preco(D0, 2, 23237, 10.0, 5.0),
        _preco(D1, 2, 23237, 8.0, 5.0),
    ]
    resultado = pergunta1(_dados(produtos, precos))
    assert [v.nome for v in resultado["altas"]] == ["Sobe"]
    assert [v.nome for v in resultado["quedas"]] == ["Cai"]


def test_caminho_bruto_mostra_chave_do_ultimo_dia():
    produtos = [_produto(1, 23237, "Pikachu"), _produto(2, 23237, "Eevee")]
    precos = [
        _preco(D0, 1, 23237, 10.0, 5.0),
        {
            **_preco(D1, 1, 23237, 11.0, 5.0),
            "chave_raw": "raw/tcgplayer/group_id=23237/data=2026-11-30/prices.json",
        },
        {
            **_preco(D1, 2, 23237, 3.0, 5.0),
            "chave_raw": "raw/tcgplayer/group_id=23237/data=2026-11-30/prices.json",
        },
    ]
    caminho = caminho_bruto(_dados(produtos, precos))
    assert caminho is not None
    assert caminho.data == D1
    assert [linha["produto"] for linha in caminho.linhas] == ["Eevee", "Pikachu"]
    assert all(linha["arquivo bruto"].endswith("prices.json") for linha in caminho.linhas)


def test_caminho_bruto_sem_precos_fica_vazio():
    assert caminho_bruto(_dados([], [])) is None
