import sys
from pathlib import Path

import duckdb
import pytest
from streamlit.testing.v1 import AppTest

from dashboard.dados import ler_dados
from dashboard.perguntas import pergunta4, placar

GOLD = Path(__file__).parents[2] / "dados_gold"
CARTEIRA = Path(__file__).parents[2] / "dados_carteira"

pytestmark = pytest.mark.integration


@pytest.fixture
def dados_reais():
    if not (GOLD / "gold" / "group_id=23237").exists():
        pytest.skip("dados_gold ausente: rode `gold --destino ./dados_gold`")
    return ler_dados(duckdb.connect(), GOLD.resolve().as_posix(), CARTEIRA.resolve().as_posix())


def test_le_as_colecoes_e_os_produtos_reais(dados_reais):
    assert len(dados_reais.colecoes) >= 1
    assert len(dados_reais.produtos) > 0
    assert any(c["group_id"] == 23237 for c in dados_reais.colecoes)


def test_concentracao_da_colecao_principal_soma_100_por_cento(dados_reais):
    raridades, concentracoes = pergunta4(dados_reais)
    assert raridades
    for conc in concentracoes:
        soma = sum(r.participacao for r in raridades if r.group_id == conc.group_id)
        assert soma == pytest.approx(1.0)


def test_placar_sem_carteiras_nao_quebra(dados_reais):
    resultado = placar(dados_reais)
    assert resultado.total_colecoes >= 0


def test_app_abre_sem_erro_com_dados_locais():
    if not GOLD.exists():
        pytest.skip("dados_gold ausente")
    sys.argv = ["app.py", "--origem", str(GOLD), "--carteira", str(CARTEIRA)]
    app = Path(__file__).parents[2] / "dashboard" / "app.py"
    at = AppTest.from_file(str(app), default_timeout=180)
    at.run()
    assert not at.exception
    assert not at.error
    assert len(at.subheader) == 6
