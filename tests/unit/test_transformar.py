import json
from datetime import date
from pathlib import Path

from silver.modelos import CambioSilver, CdiSilver, ColecaoSilver, PrecoSilver, ProdutoSilver
from silver.transformar import (
    transformar_cambio,
    transformar_cdi,
    transformar_colecao,
    transformar_precos,
    transformar_produtos,
)

FIXTURES = Path(__file__).parents[1] / "fixtures"
CHAVE = "raw/x/group_id=23237/data=2026-11-27/arquivo.json"


def _bytes(nome: str) -> bytes:
    return (FIXTURES / nome).read_bytes()


def _json(dados) -> bytes:
    return json.dumps(dados).encode("utf-8")


def test_colecao_vem_do_grupos_com_contrato():
    resultado = transformar_colecao(_bytes("tcgcsv_groups.json"), CHAVE)
    assert resultado.rejeitados == []
    (colecao,) = resultado.validos
    assert isinstance(colecao, ColecaoSilver)
    assert colecao.nome == "SV: Scarlet & Violet 151"
    assert colecao.sigla == "MEW"
    assert colecao.data_lancamento == date(2023, 9, 22)
    assert colecao.responsavel == "De Lucca"


def test_colecao_ausente_vai_para_quarentena():
    resultado = transformar_colecao(_json({"results": []}), CHAVE)
    assert resultado.validos == []
    assert resultado.rejeitados[0].motivo == "grupo 23237 ausente"


def test_produtos_da_amostra_real_mantem_cartas_e_selados():
    entradas = [(date(2026, 11, 27), CHAVE, _bytes("tcgcsv_products.json"))]
    resultado = transformar_produtos(entradas)
    assert resultado.rejeitados == []
    assert resultado.excluidos == 19
    assert len(resultado.validos) == 230
    tipos = {p.tipo_produto for p in resultado.validos}
    assert tipos == {"carta", "selado"}
    assert all(isinstance(p, ProdutoSilver) for p in resultado.validos)


def test_produto_sem_classificacao_vai_para_quarentena():
    dados = {"results": [{"productId": 9, "groupId": 23237, "name": "Brinde misterioso"}]}
    resultado = transformar_produtos([(date(2026, 11, 27), CHAVE, _json(dados))])
    assert resultado.validos == []
    assert resultado.rejeitados[0].motivo.startswith("produto sem classificação")


def test_produto_usa_a_versao_mais_recente():
    antigo = {"results": [{"productId": 1, "groupId": 23237, "name": "Booster Pack"}]}
    novo = {"results": [{"productId": 1, "groupId": 23237, "name": "Booster Pack Novo"}]}
    resultado = transformar_produtos(
        [
            (date(2026, 11, 28), "k2", _json(novo)),
            (date(2026, 11, 27), "k1", _json(antigo)),
        ]
    )
    (produto,) = resultado.validos
    assert produto.nome == "Booster Pack Novo"


def test_precos_mantem_nulo_como_nulo():
    dados = {
        "results": [
            {
                "productId": 1,
                "subTypeName": "Normal",
                "marketPrice": None,
                "lowPrice": 1.5,
                "midPrice": None,
                "highPrice": None,
            }
        ]
    }
    resultado = transformar_precos([(date(2026, 11, 27), CHAVE, _json(dados))])
    (preco,) = resultado.validos
    assert isinstance(preco, PrecoSilver)
    assert preco.market_price is None
    assert preco.low_price == 1.5
    assert preco.moeda == "USD"
    assert preco.fonte == "tcgplayer"


def test_preco_sem_product_id_vai_para_quarentena():
    dados = {"results": [{"subTypeName": "Normal", "marketPrice": 2.0}]}
    resultado = transformar_precos([(date(2026, 11, 27), CHAVE, _json(dados))])
    assert resultado.validos == []
    assert len(resultado.rejeitados) == 1


def test_cambio_aceita_so_fechamento_e_um_por_dia():
    dados = {
        "value": [
            {
                "tipoBoletim": "Abertura",
                "cotacaoCompra": 5.0,
                "cotacaoVenda": 5.1,
                "dataHoraCotacao": "2026-11-27T10:00:00.000",
            },
            {
                "tipoBoletim": "Fechamento PTAX",
                "cotacaoCompra": 5.01,
                "cotacaoVenda": 5.02,
                "dataHoraCotacao": "2026-11-27T13:00:00.000",
            },
        ]
    }
    resultado = transformar_cambio([(date(2026, 11, 27), CHAVE, _json(dados))])
    (cambio,) = resultado.validos
    assert isinstance(cambio, CambioSilver)
    assert cambio.data == date(2026, 11, 27)
    assert cambio.cotacao_venda == 5.02
    assert cambio.boletim == "Fechamento PTAX"


def test_cambio_sabado_nao_gera_linha():
    resultado = transformar_cambio([(date(2026, 11, 28), CHAVE, _bytes("ptax_sabado.json"))])
    assert resultado.validos == []
    assert resultado.rejeitados == []


def test_cdi_da_janela_real_gera_um_registro_por_dia():
    resultado = transformar_cdi([(date(2026, 11, 28), CHAVE, _bytes("cdi_janela.json"))])
    assert resultado.rejeitados == []
    assert len(resultado.validos) == len(json.loads(_bytes("cdi_janela.json")))
    assert all(isinstance(r, CdiSilver) for r in resultado.validos)
    assert resultado.validos[0].taxa_dia == 0.050788


def test_cdi_mantem_a_primeira_publicacao_e_registra_divergencia():
    primeira = [{"data": "23/11/2026", "valor": "0.050788"}]
    segunda = [{"data": "23/11/2026", "valor": "0.060000"}]
    resultado = transformar_cdi(
        [
            (date(2026, 11, 24), "k1", _json(primeira)),
            (date(2026, 11, 25), "k2", _json(segunda)),
        ]
    )
    (cdi,) = resultado.validos
    assert cdi.taxa_dia == 0.050788
    assert len(resultado.divergencias) == 1


def test_cdi_com_valor_invalido_vai_para_quarentena():
    dados = [{"data": "23/11/2026", "valor": "n/d"}]
    resultado = transformar_cdi([(date(2026, 11, 24), CHAVE, _json(dados))])
    assert resultado.validos == []
    assert resultado.rejeitados[0].campo == "taxa_dia"


def test_raw_com_estrutura_inesperada_nao_derruba_a_execucao():
    resultado = transformar_precos([(date(2026, 11, 27), CHAVE, _json({"outra": 1}))])
    assert resultado.validos == []
    assert resultado.rejeitados[0].motivo == "estrutura inesperada"
