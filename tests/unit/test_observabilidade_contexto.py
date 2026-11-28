import json
import logging
from datetime import date

import pytest

from observabilidade import execucao
from observabilidade.config import ConfigDatadog, carregar_datadog
from observabilidade.contexto import contexto_execucao
from observabilidade.logs import configurar_logs

DATA = date(2026, 11, 27)
ACTION = {
    "GITHUB_ACTIONS": "true",
    "GITHUB_SHA": "abcdef1234567",
    "GITHUB_REF_NAME": "main",
    "GITHUB_RUN_ID": "99",
    "GITHUB_WORKFLOW": "coleta-diaria",
}


@pytest.fixture
def envios(monkeypatch):
    capturados = {"logs": [], "metricas": []}
    monkeypatch.setattr(execucao, "enviar_logs", lambda c, r: capturados["logs"].append(r) or True)
    monkeypatch.setattr(
        execucao, "enviar_metricas", lambda c, s: capturados["metricas"].append(s) or True
    )
    return capturados


def test_local_e_env_dev_com_origem_local():
    assert contexto_execucao({}) == {"env": "dev", "origem": "local"}


def test_action_e_env_prod_com_commit_branch_e_run():
    contexto = contexto_execucao(ACTION)
    assert contexto == {
        "env": "prod",
        "origem": "github-actions",
        "commit": "abcdef1",
        "branch": "main",
        "run_id": "99",
        "workflow": "coleta-diaria",
    }


def test_config_carrega_o_contexto_do_ambiente():
    config = carregar_datadog({"DD_API_KEY": "a", **ACTION})
    assert config is not None
    assert config.contexto["env"] == "prod"


def test_logs_saem_com_env_e_ddtags(capsys):
    configurar_logs("silver", execucao_id="x", contexto={"env": "prod", "origem": "github-actions"})
    logging.getLogger("silver").info("ok")
    linha = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert linha["env"] == "prod"
    assert "env:prod" in linha["ddtags"]
    assert "etapa:silver" in linha["ddtags"]


def test_evento_e_metricas_levam_env_prod_na_action(envios):
    config = ConfigDatadog(api_key="a", site="datadoghq.com", contexto=contexto_execucao(ACTION))
    with execucao.observar("gold", DATA, config) as obs:
        obs.metricas["linhas_dim_produto"] = 10
    evento = envios["logs"][0][-1]
    assert evento["env"] == "prod"
    assert evento["commit"] == "abcdef1"
    assert "env:prod" in evento["ddtags"]
    tags = [t for serie in envios["metricas"][0] for t in serie["tags"]]
    assert "env:prod" in tags
    assert "origem:github-actions" in tags


def test_envia_duracao_e_contagem_de_execucao_com_resultado(envios):
    config = ConfigDatadog(api_key="a", site="datadoghq.com", contexto={"env": "dev"})
    with pytest.raises(RuntimeError), execucao.observar("coleta", DATA, config):
        raise RuntimeError("falhou")
    series = envios["metricas"][0]
    nomes = {s["metric"]: s for s in series}
    assert "colecao151.duracao_s" in nomes
    assert "colecao151.execucao" in nomes
    assert "resultado:falha" in nomes["colecao151.execucao"]["tags"]
    assert nomes["colecao151.execucao"]["points"][0]["value"] == 1.0
    assert "env:dev" in nomes["colecao151.execucao"]["tags"]
