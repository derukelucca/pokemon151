from datetime import date

from dashboard.graficos import (
    barras_raridade,
    dispersao_risco,
    linhas_colecoes,
    linhas_indices,
    tabela_concentracao,
    tabela_placar,
    tabela_variacoes,
)
from dashboard.perguntas import (
    Concentracao,
    Indices,
    Placar,
    Raridade,
    RiscoRetorno,
    ValorColecao,
    Variacao,
)

D0, D1 = date(2026, 11, 27), date(2026, 11, 30)


def _variacao():
    return Variacao(
        nome="Pikachu - 025/165",
        acabamento="Normal",
        url="https://tcgplayer/x",
        image_url="https://img/x",
        preco_inicial_brl=50.123,
        preco_atual_brl=66.456,
        retorno_brl=16.333,
        efeito_carta=0.2,
        efeito_cambio=0.1,
        efeito_cruzado=0.02,
    )


def test_tabela_variacoes_arredonda_precos_e_traz_link_e_imagem():
    tabela = tabela_variacoes([_variacao()])
    linha = tabela.iloc[0]
    assert linha["imagem"] == "https://img/x"
    assert linha["link"] == "https://tcgplayer/x"
    assert linha["preço inicial (R$)"] == 50.12
    assert linha["preço atual (R$)"] == 66.46
    assert linha["variação (R$)"] == 16.333


def test_tabela_variacoes_vazia_mantem_colunas_e_nao_quebra():
    assert tabela_variacoes([]).empty


def test_linhas_indices_intercala_as_duas_series_por_dia():
    indices = Indices(datas=[D0, D1], selados=[100.0, 110.0], cartas=[100.0, 125.0])
    linhas = linhas_indices(indices)
    assert len(linhas) == 4
    assert set(linhas["série"]) == {"média dos selados", "cartas Double Rare ou mais"}
    assert linhas[linhas["série"] == "cartas Double Rare ou mais"]["índice"].tolist() == [
        100.0,
        125.0,
    ]


def test_linhas_colecoes_empilha_cada_colecao():
    series = {
        "SV 151": [
            ValorColecao(23237, "SV 151", D0, 100.0),
            ValorColecao(23237, "SV 151", D1, 120.0),
        ],
        "ME01": [ValorColecao(24380, "ME01", D0, 100.0)],
    }
    linhas = linhas_colecoes(series)
    assert len(linhas) == 3
    assert set(linhas["coleção"]) == {"SV 151", "ME01"}


def test_barras_raridade_usa_valor_e_nome_da_colecao():
    raridades = [Raridade(23237, "SV 151", "Rare", 30.0, 0.6)]
    tabela = barras_raridade(raridades)
    assert tabela.iloc[0]["valor (R$)"] == 30.0
    assert tabela.iloc[0]["coleção"] == "SV 151"


def test_tabela_concentracao_traz_cartas_e_total():
    tabela = tabela_concentracao([Concentracao(23237, "SV 151", 3, 40)])
    assert tabela.iloc[0]["cartas que somam 80%"] == 3
    assert tabela.iloc[0]["total de cartas"] == 40


def test_dispersao_risco_tem_retorno_e_volatilidade():
    tabela = dispersao_risco([RiscoRetorno(23237, "SV 151", 0.1, 0.02)])
    assert tabela.iloc[0]["risco (volatilidade)"] == 0.02
    assert tabela.iloc[0]["retorno"] == 0.1


def test_tabela_placar_arredonda_valor_e_mantem_metricas():
    linha = {
        "colecao": "SV 151",
        "carteira": "selado",
        "valor_brl": 1012.3456,
        "retorno_acumulado": 0.012,
        "excesso_cdi": -0.001,
        "perda_maxima": 0.05,
        "dias_preco_carregado": 0,
    }
    tabela = tabela_placar(Placar([linha], 0, 1, 0, None))
    registro = tabela.iloc[0]
    assert registro["valor (R$)"] == 1012.35
    assert registro["dias com preço carregado"] == 0
    assert registro["perda máxima"] == 0.05
