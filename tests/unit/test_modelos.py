import json
from datetime import date, datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

from silver.modelos import (
    CambioSilver,
    CdiSilver,
    ColecaoSilver,
    PrecoSilver,
    ProdutoSilver,
    classificar_produto,
)

FIXTURES = Path(__file__).parents[1] / "fixtures"
CHAVE = "raw/x/group_id=23237/data=2026-11-27/arquivo.json"


def _produtos_da_amostra():
    return json.loads((FIXTURES / "tcgcsv_products.json").read_text(encoding="utf-8"))["results"]


def _tem_numero(produto) -> bool:
    return any(e["name"] == "Number" for e in produto.get("extendedData", []))


@pytest.mark.parametrize(
    "nome, tem_numero, esperado",
    [
        ("Pikachu", True, "carta"),
        ("151 Booster Pack", False, "selado"),
        ("151 Booster Bundle Display", False, "selado"),
        ("151 Elite Trainer Box", False, "selado"),
        ("151 Mini Tin [Gengar & Poliwag]", False, "selado"),
        ("151 Ultra-Premium Collection", False, "selado"),
        ("151: Zapdos ex Collection", False, "selado"),
        ("Blooming Waters Premium Collection", False, "selado"),
        ("Costco Scarlet & Violet 151 Zapdos ex & Alakazam ex Bundle", False, "selado"),
        ("151 Booster Bundle Display Case", False, None),
        ("151 Binder Collection", False, None),
        ("151 Poster Collection", False, None),
        ("Code Card - 151 Booster Pack", False, None),
        ("Produto desconhecido", False, None),
    ],
)
def test_classificacao_de_produto(nome, tem_numero, esperado):
    assert classificar_produto(nome, tem_numero) == esperado


def test_amostra_real_gera_22_selados_e_19_fora():
    classes = [classificar_produto(p["name"], _tem_numero(p)) for p in _produtos_da_amostra()]
    assert classes.count("selado") == 22
    assert classes.count("carta") == 208
    assert classes.count(None) == 19


def test_nenhum_acessorio_entra_como_selado():
    selados = [
        p["name"]
        for p in _produtos_da_amostra()
        if classificar_produto(p["name"], _tem_numero(p)) == "selado"
    ]
    assert not any(
        trecho in nome for nome in selados for trecho in ("Case", "Binder", "Poster", "Code Card")
    )


def test_colecao_aceita_dados_validos():
    colecao = ColecaoSilver(
        group_id=23237,
        nome="SV: Scarlet & Violet 151",
        sigla="MEW",
        data_lancamento=date(2023, 9, 22),
        responsavel="De Lucca",
    )
    assert colecao.data_lancamento == date(2023, 9, 22)


def test_produto_rejeita_tipo_fora_do_contrato():
    with pytest.raises(ValidationError):
        ProdutoSilver(
            product_id=1,
            group_id=23237,
            nome="x",
            tipo_produto="acessorio",
            raridade=None,
            numero=None,
            image_url=None,
            url=None,
        )


def test_preco_aceita_nulo_e_rejeita_texto():
    preco = PrecoSilver(
        data=date(2026, 11, 27),
        product_id=1,
        group_id=23237,
        acabamento="Normal",
        market_price=None,
        low_price=1.0,
        mid_price=None,
        high_price=None,
        moeda="USD",
        fonte="tcgplayer",
        chave_raw=CHAVE,
    )
    assert preco.market_price is None
    with pytest.raises(ValidationError):
        PrecoSilver(**{**preco.model_dump(), "market_price": "caro"})


def test_cambio_so_aceita_fechamento_ptax():
    base = {
        "data": date(2026, 11, 27),
        "cotacao_compra": 5.0,
        "cotacao_venda": 5.1,
        "data_hora_cotacao": datetime(2026, 11, 27, 13, 0),
        "chave_raw": CHAVE,
    }
    CambioSilver(**base, boletim="Fechamento PTAX")
    with pytest.raises(ValidationError):
        CambioSilver(**base, boletim="Abertura")


def test_cdi_converte_taxa_e_rejeita_texto_invalido():
    cdi = CdiSilver(data=date(2026, 11, 23), taxa_dia=0.050788, chave_raw=CHAVE)
    assert cdi.taxa_dia == pytest.approx(0.050788)
    with pytest.raises(ValidationError):
        CdiSilver(data=date(2026, 11, 23), taxa_dia="x", chave_raw=CHAVE)
