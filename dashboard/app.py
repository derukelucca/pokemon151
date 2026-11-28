import argparse
import sys
from pathlib import Path

import duckdb
import streamlit as st

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from coleta.config import carregar_s3
from dashboard.dados import Dados, ler_dados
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
    caminho_bruto,
    pergunta1,
    pergunta2,
    pergunta3,
    pergunta4,
    pergunta5,
    placar,
)
from gold.conexao import conectar

MENSAGEM_SEM_DADOS = "Dados insuficientes: são necessários pelo menos dois dias de coleta."
COLECAO_PRINCIPAL = "SV 151"


def _argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--origem", default=None)
    parser.add_argument("--carteira", default=None)
    args, _ = parser.parse_known_args(sys.argv[1:])
    return args


@st.cache_data(ttl=3600)
def carregar(origem: str | None, carteira: str | None) -> Dados:
    if origem and carteira:
        base_gold = Path(origem).resolve().as_posix()
        base_carteira = Path(carteira).resolve().as_posix()
        con = duckdb.connect()
    else:
        config = carregar_s3()
        base_gold = base_carteira = f"s3://{config.bucket}"
        con = conectar(config)
    return ler_dados(con, base_gold, base_carteira)


def _nomes_colecao(dados: Dados) -> dict[int, str]:
    return {c["group_id"]: c["nome"] for c in dados.colecoes}


def secao_pergunta1(dados: Dados) -> None:
    st.subheader("1. Quais cartas mais valorizaram e desvalorizaram?")
    st.caption(
        "Variação em reais entre o primeiro e o último dia, com preço de pelo menos US$ 1 "
        "no primeiro dia. Decomposição: efeito da carta, efeito do câmbio e efeito cruzado."
    )
    resultado = pergunta1(dados)
    if not resultado["altas"] and not resultado["quedas"]:
        st.info(MENSAGEM_SEM_DADOS)
        return
    colunas = st.columns(2)
    with colunas[0]:
        st.markdown("**Maiores altas**")
        st.dataframe(tabela_variacoes(resultado["altas"]), hide_index=True)
    with colunas[1]:
        st.markdown("**Maiores quedas**")
        st.dataframe(tabela_variacoes(resultado["quedas"]), hide_index=True)


def secao_pergunta2(dados: Dados) -> None:
    st.subheader("2. O selado guardou valor melhor que as cartas avulsas?")
    st.caption("Índice base 100 no primeiro dia: média dos selados contra soma das cartas.")
    indices = pergunta2(dados)
    if len(indices.datas) < 2:
        st.info(MENSAGEM_SEM_DADOS)
        return
    st.line_chart(linhas_indices(indices), x="data", y="índice", color="série")


def secao_pergunta3(dados: Dados) -> None:
    st.subheader("3. Qual coleção da turma valorizou mais?")
    st.caption(
        "Valor de um exemplar de cada carta, índice base 100 no primeiro dia, "
        "com a PTAX de venda no mesmo gráfico."
    )
    series = pergunta3(dados)
    if not series or all(len(pontos) < 2 for pontos in series.values()):
        st.info(MENSAGEM_SEM_DADOS)
        return
    st.line_chart(linhas_colecoes(series), x="data", y="índice", color="coleção")
    st.write(f"Destaque da sua coleção: **{COLECAO_PRINCIPAL}**")


def secao_pergunta4(dados: Dados) -> None:
    st.subheader("4. Onde está concentrado o valor de cada coleção?")
    st.caption("Participação de cada raridade no valor da coleção no último dia.")
    raridades, concentracoes = pergunta4(dados)
    if not raridades:
        st.info(MENSAGEM_SEM_DADOS)
        return
    st.bar_chart(
        barras_raridade(raridades),
        x="coleção",
        y="valor (R$)",
        color="raridade",
        stack="normalize",
    )
    st.dataframe(tabela_concentracao(concentracoes), hide_index=True)


def secao_pergunta5(dados: Dados) -> None:
    st.subheader("5. Quais cartas deram mais retorno para o risco?")
    st.caption(
        "Cartas com pelo menos US$ 5 no primeiro dia. Risco: desvio-padrão dos retornos diários em reais."
    )
    riscos = pergunta5(dados)
    if not riscos:
        st.info(MENSAGEM_SEM_DADOS)
        return
    st.scatter_chart(
        dispersao_risco(riscos), x="risco (volatilidade)", y="retorno", color="coleção"
    )


def secao_placar(dados: Dados) -> None:
    st.subheader("Desafio: placar das carteiras")
    st.caption("Carteiras de R$ 1.000 no primeiro dia, avaliadas no último dia.")
    taxa = st.radio("Taxa de venda", [0.15, 0.0], format_func=lambda t: f"{int(t * 100)}%")
    resultado = placar(dados, taxa)
    if not resultado.linhas:
        st.info(MENSAGEM_SEM_DADOS)
        return
    st.dataframe(tabela_placar(resultado), hide_index=True)
    st.write(
        f"Selado ganhou do CDI em **{resultado.selado_ganhou_cdi}** de "
        f"**{resultado.total_colecoes}** coleções. "
        f"Cesta de raras ganhou do dólar parado em **{resultado.cesta_ganhou_dolar}**."
    )
    if resultado.menor_perda:
        menor = resultado.menor_perda
        st.write(
            f"Menor perda máxima: **{menor['carteira']}** da {menor['colecao']} "
            f"({menor['perda_maxima']:.2%})."
        )


def secao_origem(dados: Dados) -> None:
    st.subheader("Origem dos dados: do número da tabela até o arquivo bruto")
    st.caption(
        "Cada preço da gold traz a chave do arquivo bruto de onde saiu. "
        "Abaixo, os preços do último dia da coleção principal."
    )
    caminho = caminho_bruto(dados)
    if caminho is None:
        st.info(MENSAGEM_SEM_DADOS)
        return
    st.write(
        f"Dia: **{caminho.data.isoformat()}**. Arquivo bruto: `{caminho.linhas[0]['arquivo bruto']}`"
    )
    st.dataframe(caminho.linhas, hide_index=True)


def main() -> None:
    st.set_page_config(page_title="Cartas Pokémon como ativo de coleção", layout="wide")
    st.title("Cartas Pokémon como ativo de coleção")
    st.caption(
        "Todos os valores em reais (R$), pela cotação de venda do dia. Tabelas trazem o preço em dólar."
    )

    args = _argumentos()
    try:
        dados = carregar(args.origem, args.carteira)
    except (duckdb.Error, ValueError, OSError) as erro:
        st.error(f"Não foi possível ler os dados: {erro}")
        return

    secoes = [
        secao_pergunta1,
        secao_pergunta2,
        secao_pergunta3,
        secao_pergunta4,
        secao_pergunta5,
        secao_placar,
        secao_origem,
    ]
    titulos = [
        "Pergunta 1",
        "Pergunta 2",
        "Pergunta 3",
        "Pergunta 4",
        "Pergunta 5",
        "Desafio",
        "Origem",
    ]
    for aba, secao in zip(st.tabs(titulos), secoes, strict=True):
        with aba:
            secao(dados)


main()
