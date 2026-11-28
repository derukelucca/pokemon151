from datetime import date

import pytest

from observabilidade import execucao
from observabilidade.config import ConfigDatadog
from observabilidade.logs import configurar_logs

CONFIG = ConfigDatadog(api_key="chave", site="datadoghq.com")
DATA = date(2026, 11, 27)


@pytest.fixture
def envios(monkeypatch):
    capturados = {"logs": [], "metricas": []}
    monkeypatch.setattr(execucao, "enviar_logs", lambda c, r: capturados["logs"].append(r) or True)
    monkeypatch.setattr(
        execucao, "enviar_metricas", lambda c, s: capturados["metricas"].append(s) or True
    )
    return capturados


def test_sucesso_envia_evento_ok_com_duracao_e_data(envios):
    with execucao.observar("coleta", DATA, CONFIG):
        pass
    (registros,) = envios["logs"]
    evento = registros[-1]
    assert evento["evento"] == "execucao"
    assert evento["resultado"] == "ok"
    assert evento["etapa"] == "coleta"
    assert evento["data_referencia"] == "2026-11-27"
    assert evento["duracao_s"] >= 0


def test_excecao_envia_falha_e_relanca(envios):
    with pytest.raises(RuntimeError), execucao.observar("gold", DATA, CONFIG):
        raise RuntimeError("quebrou")
    evento = envios["logs"][0][-1]
    assert evento["resultado"] == "falha"


def test_codigo_de_saida_diferente_de_zero_vira_falha(envios):
    with execucao.observar("silver", DATA, CONFIG) as obs:
        obs.codigo = 1
    assert envios["logs"][0][-1]["resultado"] == "falha"


def test_sem_config_nao_envia_nada(envios):
    with execucao.observar("coleta", DATA, None) as obs:
        obs.metricas["produtos"] = 3
    assert envios == {"logs": [], "metricas": []}


def test_logs_da_etapa_vao_junto_com_o_evento(envios, capsys):
    coletor = configurar_logs("coleta", execucao_id="exec-9")
    with execucao.observar("coleta", DATA, CONFIG, coletor):
        import logging

        logging.getLogger("coleta").info("passo")
    registros = envios["logs"][0]
    assert any(r["message"] == "passo" for r in registros)
    assert registros[-1]["execucao_id"] == "exec-9"


def test_metricas_saem_com_tags_da_etapa_e_data(envios):
    with execucao.observar("carteira", DATA, CONFIG) as obs:
        obs.metricas["carteiras_montadas"] = 5
    (series,) = envios["metricas"]
    serie = series[0]
    assert serie["metric"] == "colecao151.carteiras_montadas"
    assert "etapa:carteira" in serie["tags"]
    assert "data:2026-11-27" in serie["tags"]
    assert "group_id:23237" in serie["tags"]
