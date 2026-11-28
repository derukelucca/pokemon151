import pytest

from carteira.montagem import (
    CAPITAL_BRL,
    CARTEIRAS,
    CDI,
    CESTA,
    DOLAR,
    PPP,
    SELADO,
    Preco,
    melhores_precos,
    montar_cesta,
    montar_todas,
)

VENDA = 5.543


def _produtos():
    produtos = {}
    cartas = [
        (501, "Psyduck - 175/165", "Illustration Rare"),
        (502, "Poliwhirl - 176/165", "Illustration Rare"),
        (503, "Pikachu - 173/165", "Illustration Rare"),
        (504, "Pikachu - 025/165", "Common"),
    ]
    for pid, nome, raridade in cartas:
        produtos[pid] = {"nome": nome, "tipo_produto": "carta", "raridade": raridade}
    produtos[601] = {"nome": "151 Booster Bundle", "tipo_produto": "selado", "raridade": None}
    produtos[602] = {"nome": "151 Booster Pack", "tipo_produto": "selado", "raridade": None}
    produtos[603] = {"nome": "151 Elite Trainer Box", "tipo_produto": "selado", "raridade": None}
    return produtos


def _precos():
    return [
        Preco(501, "Holofoil", 50.29),
        Preco(502, "Holofoil", 31.33),
        Preco(503, "Holofoil", 47.96),
        Preco(504, "Normal", 0.28),
        Preco(601, "Normal", 160.95),
        Preco(602, "Normal", 27.17),
        Preco(603, "Normal", 485.61),
    ]


def test_ppp_compra_as_tres_ilustracoes_uma_unidade_cada():
    carteira = montar_todas(_produtos(), _precos(), VENDA)[PPP]
    nomes = sorted(p.nome for p in carteira.posicoes)
    assert nomes == ["Pikachu - 173/165", "Poliwhirl - 176/165", "Psyduck - 175/165"]
    assert all(p.unidades == 1 for p in carteira.posicoes)
    gasto = CAPITAL_BRL - carteira.caixa_brl
    assert gasto == pytest.approx(718.26, abs=0.01)


def test_selado_escolhe_o_maior_preco_que_cabe_em_unidades_inteiras():
    carteira = montar_todas(_produtos(), _precos(), VENDA)[SELADO]
    (posicao,) = carteira.posicoes
    assert posicao.nome == "151 Booster Bundle"
    assert posicao.unidades == 1
    assert carteira.caixa_brl == pytest.approx(1000 - 160.95 * VENDA, abs=0.01)


def test_selado_nao_escolhe_o_que_nao_cabe():
    carteira = montar_todas(_produtos(), _precos(), VENDA)[SELADO]
    assert all(p.nome != "151 Elite Trainer Box" for p in carteira.posicoes)


def test_cesta_so_compra_cartas_que_cabem_nos_cem_reais():
    carteira = montar_todas(_produtos(), _precos(), VENDA)[CESTA]
    (posicao,) = carteira.posicoes
    assert posicao.nome == "Pikachu - 025/165"
    assert posicao.unidades == 64
    assert carteira.caixa_brl == pytest.approx(1000 - 64 * 0.28 * VENDA, abs=0.01)


def test_cesta_compra_quando_a_carta_cabe_nos_cem_reais():
    produtos = {701: {"nome": "Magikarp - 001/165", "tipo_produto": "carta", "raridade": "Common"}}
    precos = [Preco(701, "Normal", 5.0)]
    carteira = montar_cesta(produtos, melhores_precos(precos), VENDA)
    (posicao,) = carteira.posicoes
    assert posicao.unidades == 3
    assert carteira.caixa_brl == pytest.approx(1000 - 3 * 5.0 * VENDA, abs=0.01)


def test_dolar_converte_pela_venda_do_primeiro_dia():
    carteira = montar_todas(_produtos(), _precos(), VENDA)[DOLAR]
    assert carteira.dolar_usd == pytest.approx(1000 / VENDA)


def test_cdi_comeca_todo_em_caixa():
    carteira = montar_todas(_produtos(), _precos(), VENDA)[CDI]
    assert carteira.caixa_brl == CAPITAL_BRL
    assert carteira.posicoes == []


def test_todas_as_cinco_carteiras_existem():
    assert set(montar_todas(_produtos(), _precos(), VENDA)) == set(CARTEIRAS)


def test_acrescentar_precos_de_outro_dia_nao_muda_a_montagem():
    base = montar_todas(_produtos(), _precos(), VENDA)
    with_extra = montar_todas(_produtos(), _precos(), VENDA)
    assert base[PPP].posicoes == with_extra[PPP].posicoes
    assert base[SELADO].posicoes == with_extra[SELADO].posicoes


def test_ppp_sem_preco_no_primeiro_dia_falha_alto():
    precos = [p for p in _precos() if p.product_id != 501]
    with pytest.raises(ValueError, match="sem preço"):
        montar_todas(_produtos(), precos, VENDA)
