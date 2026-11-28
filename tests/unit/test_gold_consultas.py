from datetime import date
from pathlib import Path

import duckdb
import pytest

from gold.consultas import construir, registrar_silver
from gold.entrada import listar_local, selecionar
from silver.escrita import serializar
from silver.modelos import CambioSilver, CdiSilver, ColecaoSilver, PrecoSilver, ProdutoSilver

CHAVE = "raw/x/group_id=23237/data=2026-10-09/arquivo.json"


def _gravar(raiz: Path, registros_por_tabela: dict[str, list]) -> None:
    for tabela, registros in registros_por_tabela.items():
        for caminho, conteudo in serializar(tabela, registros).items():
            destino = raiz / caminho
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(conteudo)


def _colecao(nome: str, group_id: int = 23237) -> ColecaoSilver:
    return ColecaoSilver(
        group_id=group_id,
        nome=nome,
        sigla="TST",
        data_lancamento=date(2023, 9, 22),
        responsavel="De Lucca",
    )


def _produto(product_id: int, nome: str, tipo: str = "selado") -> ProdutoSilver:
    return ProdutoSilver(
        product_id=product_id,
        group_id=23237,
        nome=nome,
        tipo_produto=tipo,
        raridade=None,
        numero=None,
        image_url=None,
        url=None,
    )


def _preco(dia: date, market: float | None, product_id: int = 1) -> PrecoSilver:
    return PrecoSilver(
        data=dia,
        product_id=product_id,
        group_id=23237,
        acabamento="Normal",
        market_price=market,
        low_price=market,
        mid_price=market,
        high_price=market,
        moeda="USD",
        fonte="tcgplayer",
        chave_raw=CHAVE,
    )


def _cambio(dia: date, venda: float) -> CambioSilver:
    return CambioSilver(
        data=dia,
        cotacao_compra=venda - 0.01,
        cotacao_venda=venda,
        data_hora_cotacao=f"{dia.isoformat()}T13:00:00",
        boletim="Fechamento PTAX",
        chave_raw=CHAVE,
    )


@pytest.fixture
def gold(tmp_path: Path):
    _gravar(
        tmp_path,
        {
            "colecao": [_colecao("SV: Scarlet & Violet 151")],
            "produto": [
                _produto(1, "151 Booster Bundle Display"),
                _produto(2, "151 Elite Trainer Box"),
                _produto(3, "151 Mini Tin [Gengar & Poliwag]"),
                _produto(4, "151 Ultra-Premium Collection"),
                _produto(5, "151 Booster Pack"),
                _produto(6, "Pikachu", tipo="carta"),
            ],
            "cambio_diario": [
                _cambio(date(2026, 10, 9), 5.00),
                _cambio(date(2026, 10, 13), 5.10),
            ],
            "cdi_diario": [CdiSilver(data=date(2026, 10, 9), taxa_dia=0.05, chave_raw=CHAVE)],
            "preco_diario": [
                _preco(date(2026, 10, 9), 100.0),
                _preco(date(2026, 10, 10), 100.0),
                _preco(date(2026, 10, 11), 100.0),
                _preco(date(2026, 10, 12), 100.0),
                _preco(date(2026, 10, 13), 100.0),
                _preco(date(2026, 10, 13), None, product_id=2),
            ],
        },
    )
    con = duckdb.connect()
    registrar_silver(con, selecionar(listar_local(tmp_path)).aceitos)
    return construir(con)


def test_serie_pelo_prefixo_do_nome(tmp_path: Path):
    _gravar(
        tmp_path,
        {
            "colecao": [
                _colecao("SV: Scarlet & Violet 151"),
                _colecao("ME01: Mega Evolution", group_id=23237),
            ]
        },
    )
    con = duckdb.connect()
    registrar_silver(con, selecionar(listar_local(tmp_path)).aceitos)
    tabelas = construir(con)
    series = {r["serie"] for r in tabelas["dim_colecao"].to_pylist()}
    assert series <= {"Scarlet & Violet", "Mega Evolution", "Outra"}
    assert "Scarlet & Violet" in series


def test_categoria_do_selado(gold):
    produtos = {p["product_id"]: p for p in gold["dim_produto"].to_pylist()}
    assert produtos[1]["categoria_selado"] == "Booster Bundle"
    assert produtos[2]["categoria_selado"] == "Elite Trainer Box"
    assert produtos[3]["categoria_selado"] == "Mini Tin"
    assert produtos[4]["categoria_selado"] == "Collection"
    assert produtos[5]["categoria_selado"] == "Outro"
    assert produtos[6]["categoria_selado"] is None


def test_dia_da_semana_e_calendario_continuo(gold):
    dias = {d["data"]: d for d in gold["dim_data"].to_pylist()}
    assert dias[date(2026, 10, 9)]["dia_semana"] == "Sexta"
    assert date(2026, 10, 10) in dias and date(2026, 10, 11) in dias


def test_semana_09_a_13_usa_a_cotacao_do_dia_ou_a_anterior(gold):
    precos = {(p["data"], p["product_id"]): p for p in gold["fato_preco_diario"].to_pylist()}
    assert precos[(date(2026, 10, 9), 1)]["market_price_brl"] == pytest.approx(500.0)
    assert precos[(date(2026, 10, 10), 1)]["data_ptax"] == date(2026, 10, 9)
    assert precos[(date(2026, 10, 10), 1)]["market_price_brl"] == pytest.approx(500.0)
    assert precos[(date(2026, 10, 12), 1)]["data_ptax"] == date(2026, 10, 9)
    assert precos[(date(2026, 10, 13), 1)]["market_price_brl"] == pytest.approx(510.0)


def test_cotacao_nunca_vem_do_futuro(gold):
    for linha in gold["fato_preco_diario"].to_pylist():
        assert linha["data_ptax"] <= linha["data"]


def test_nulo_em_usd_resulta_em_nulo_em_reais(gold):
    precos = {(p["data"], p["product_id"]): p for p in gold["fato_preco_diario"].to_pylist()}
    linha = precos[(date(2026, 10, 13), 2)]
    assert linha["market_price_usd"] is None
    assert linha["market_price_brl"] is None


def test_decomposicao_cambial_fecha(gold):
    precos = {(p["data"], p["product_id"]): p for p in gold["fato_preco_diario"].to_pylist()}
    inicio, fim = precos[(date(2026, 10, 9), 1)], precos[(date(2026, 10, 13), 1)]
    r_usd = fim["market_price_usd"] / inicio["market_price_usd"] - 1
    r_cambio = fim["cotacao_aplicada"] / inicio["cotacao_aplicada"] - 1
    r_brl = fim["market_price_brl"] / inicio["market_price_brl"] - 1
    assert (1 + r_brl) == pytest.approx((1 + r_usd) * (1 + r_cambio), abs=1e-9)


def test_cdi_zero_em_dia_sem_taxa(gold):
    cambio = {c["data"]: c for c in gold["fato_cambio_diario"].to_pylist()}
    assert cambio[date(2026, 10, 9)]["taxa_cdi_dia"] == pytest.approx(0.05)
    assert cambio[date(2026, 10, 10)]["taxa_cdi_dia"] == 0.0


def test_acabamentos_distintos(gold):
    assert gold["dim_acabamento"].column("acabamento").to_pylist() == ["Normal"]


def test_feriado_sem_ptax_usa_a_cotacao_do_dia_util_anterior(tmp_path: Path):
    feriado = date(2026, 4, 21)
    _gravar(
        tmp_path,
        {
            "colecao": [_colecao("SV: Scarlet & Violet 151")],
            "produto": [_produto(1, "Pikachu", tipo="carta")],
            "cambio_diario": [_cambio(date(2026, 4, 20), 5.00), _cambio(date(2026, 4, 22), 5.20)],
            "preco_diario": [_preco(feriado, 100.0)],
        },
    )
    con = duckdb.connect()
    registrar_silver(con, selecionar(listar_local(tmp_path)).aceitos)
    tabelas = construir(con)
    preco = tabelas["fato_preco_diario"].to_pylist()[0]
    assert preco["data_ptax"] == date(2026, 4, 20)
    assert preco["market_price_brl"] == pytest.approx(500.0)
    assert preco["chave_raw"] == CHAVE
    cambio = {c["data"]: c for c in tabelas["fato_cambio_diario"].to_pylist()}
    assert cambio[feriado]["data_ptax"] == date(2026, 4, 20)
    assert cambio[feriado]["cotacao_venda"] == pytest.approx(5.00)
