import json
import logging

import pytest

from observabilidade.logs import MARCA, configurar_logs


@pytest.fixture(autouse=True)
def limpar_raiz():
    raiz = logging.getLogger()
    antes = list(raiz.handlers)
    yield
    for handler in list(raiz.handlers):
        if handler not in antes:
            raiz.removeHandler(handler)


def test_saida_e_json_com_campos_da_spec(capsys):
    configurar_logs("coleta", execucao_id="exec-1")
    logging.getLogger("coleta").info("gravado %d", 3)
    linha = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert linha["message"] == "gravado 3"
    assert linha["service"] == "colecao151"
    assert linha["etapa"] == "coleta"
    assert linha["execucao_id"] == "exec-1"
    assert linha["nivel"] == "info"
    assert linha["logger"] == "coleta"
    assert "timestamp" in linha


def test_coletor_guarda_os_registros(capsys):
    coletor = configurar_logs("silver")
    logging.getLogger("silver").warning("quarentena: %s", "x")
    capsys.readouterr()
    assert len(coletor.registros) == 1
    assert coletor.registros[0]["nivel"] == "warning"
    assert coletor.registros[0]["etapa"] == "silver"


def test_configurar_de_novo_nao_duplica_handlers():
    configurar_logs("coleta")
    configurar_logs("gold")
    marcados = [h for h in logging.getLogger().handlers if getattr(h, MARCA, False)]
    assert len(marcados) == 2


def test_gera_execucao_id_quando_nao_informado():
    coletor = configurar_logs("carteira")
    assert coletor.formatador.execucao_id
