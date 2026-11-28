import io
import json
import urllib.error
from pathlib import Path

import pytest

from observabilidade import painel
from observabilidade.painel import (
    ClienteApi,
    ErroPainel,
    carregar_credenciais,
    carregar_definicoes,
    sincronizar_dashboard,
    sincronizar_monitores,
)

CREDENCIAIS = painel.CredenciaisApp(api_key="api", app_key="app", site="datadoghq.com")


class Resposta:
    def __init__(self, corpo: object):
        self.corpo = corpo

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self) -> bytes:
        return json.dumps(self.corpo).encode("utf-8")


class Falso:
    def __init__(self, respostas: dict[tuple[str, str], object]):
        self.respostas = respostas
        self.chamadas: list[tuple[str, str, object]] = []

    def __call__(self, pedido, *, timeout):
        caminho = pedido.full_url.replace("https://api.datadoghq.com", "")
        corpo = json.loads(pedido.data) if pedido.data else None
        self.chamadas.append((pedido.get_method(), caminho, corpo))
        return Resposta(self.respostas.get((pedido.get_method(), caminho), {}))


def test_credenciais_exigem_as_duas_chaves():
    with pytest.raises(ErroPainel, match="DD_APP_KEY"):
        carregar_credenciais({"DD_API_KEY": "a"})


def test_credenciais_usam_site_padrao():
    creds = carregar_credenciais({"DD_API_KEY": "a", "DD_APP_KEY": "b"})
    assert creds.site == "datadoghq.com"


def test_dashboard_novo_e_criado():
    falso = Falso({("GET", "/api/v1/dashboard"): {"dashboards": []}})
    cliente = ClienteApi(CREDENCIAIS, falso)
    assert sincronizar_dashboard(cliente, {"title": "X"}) == "criado"
    assert falso.chamadas[-1][:2] == ("POST", "/api/v1/dashboard")


def test_dashboard_existente_e_atualizado_pelo_id():
    falso = Falso({("GET", "/api/v1/dashboard"): {"dashboards": [{"id": "abc", "title": "X"}]}})
    cliente = ClienteApi(CREDENCIAIS, falso)
    assert sincronizar_dashboard(cliente, {"title": "X"}) == "atualizado"
    assert falso.chamadas[-1][:2] == ("PUT", "/api/v1/dashboard/abc")


def test_monitores_criam_ou_atualizam_e_marcam_o_projeto():
    existentes = [{"id": 7, "name": "Monitor A"}]
    falso = Falso({("GET", "/api/v1/monitor?monitor_tags=projeto:colecao151"): existentes})
    cliente = ClienteApi(CREDENCIAIS, falso)
    resultados = sincronizar_monitores(
        cliente, [{"name": "Monitor A", "query": "q"}, {"name": "Monitor B", "query": "r"}]
    )
    assert resultados == ["Monitor A: atualizado", "Monitor B: criado"]
    metodos = [(m, c) for m, c, _ in falso.chamadas[1:]]
    assert metodos == [("PUT", "/api/v1/monitor/7"), ("POST", "/api/v1/monitor")]
    assert all(corpo["tags"] == ["projeto:colecao151"] for _, _, corpo in falso.chamadas[1:])


def test_recusa_da_api_vira_erro_claro():
    def recusa(pedido, timeout):
        raise urllib.error.HTTPError(
            pedido.full_url, 403, "proibido", {}, io.BytesIO(b"sem escrita")
        )

    cliente = ClienteApi(CREDENCIAIS, recusa)
    with pytest.raises(ErroPainel, match="HTTP 403"):
        cliente.requisitar("POST", "/api/v1/dashboard", {})


def test_definicoes_versionadas_sao_json_valido():
    dashboard, monitores = carregar_definicoes()
    assert dashboard["title"]
    nomes = {m["name"] for m in monitores}
    assert {"Coleção 151: etapa com falha", "Coleção 151: quarentena acima de zero"} <= nomes


def test_todo_monitor_avalia_so_producao():
    _, monitores = carregar_definicoes()
    assert monitores
    for monitor in monitores:
        assert "env:prod" in monitor["query"], monitor["name"]


def test_main_sem_chaves_sai_com_erro(capsys):
    assert painel.main([], ambiente={}) == 1


def test_main_com_pasta_inexistente_sai_com_erro(tmp_path: Path):
    ambiente = {"DD_API_KEY": "a", "DD_APP_KEY": "b"}
    assert painel.main(["--definicoes", str(tmp_path)], ambiente=ambiente) == 1
