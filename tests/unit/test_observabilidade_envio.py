import json
import urllib.error

import pytest

from observabilidade import envio
from observabilidade.config import ConfigDatadog

CONFIG = ConfigDatadog(api_key="chave-teste", site="datadoghq.com")


class Resposta:
    def __init__(self, status: int):
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


@pytest.fixture
def sem_espera(monkeypatch):
    monkeypatch.setattr(envio.time, "sleep", lambda _s: None)


def _erro_http(codigo: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError("http://x", codigo, "erro", {}, None)


def test_envia_logs_com_chave_no_cabecalho(monkeypatch):
    chamadas = []

    def falso(pedido, timeout):
        chamadas.append(pedido)
        return Resposta(202)

    monkeypatch.setattr(envio.urllib.request, "urlopen", falso)
    assert envio.enviar_logs(CONFIG, [{"message": "oi"}]) is True
    pedido = chamadas[0]
    assert pedido.full_url == "https://http-intake.logs.datadoghq.com/api/v2/logs"
    assert pedido.get_header("Dd-api-key") == "chave-teste"
    assert json.loads(pedido.data) == [{"message": "oi"}]


def test_envia_metricas_no_endpoint_de_series(monkeypatch):
    chamadas = []
    monkeypatch.setattr(
        envio.urllib.request,
        "urlopen",
        lambda pedido, timeout: chamadas.append(pedido) or Resposta(202),
    )
    serie = envio.metrica("produtos", 3, 1700000000, ["etapa:coleta"])
    assert envio.enviar_metricas(CONFIG, [serie]) is True
    assert chamadas[0].full_url == "https://api.datadoghq.com/api/v2/series"
    corpo = json.loads(chamadas[0].data)
    assert corpo["series"][0]["metric"] == "colecao151.produtos"
    assert corpo["series"][0]["points"][0]["value"] == 3.0


def test_tenta_de_novo_em_erro_de_rede_e_depois_desiste(monkeypatch, sem_espera):
    tentativas = []

    def falso(pedido, timeout):
        tentativas.append(1)
        raise urllib.error.URLError("sem rede")

    monkeypatch.setattr(envio.urllib.request, "urlopen", falso)
    assert envio.enviar_logs(CONFIG, [{"message": "x"}]) is False
    assert len(tentativas) == envio.TENTATIVAS


def test_repete_em_5xx_e_sucede_na_segunda(monkeypatch, sem_espera):
    respostas = [_erro_http(503), Resposta(202)]

    def falso(pedido, timeout):
        proxima = respostas.pop(0)
        if isinstance(proxima, Exception):
            raise proxima
        return proxima

    monkeypatch.setattr(envio.urllib.request, "urlopen", falso)
    assert envio.enviar_logs(CONFIG, [{"message": "x"}]) is True
    assert respostas == []


def test_nao_repete_em_erro_do_cliente(monkeypatch, sem_espera):
    tentativas = []

    def falso(pedido, timeout):
        tentativas.append(1)
        raise _erro_http(403)

    monkeypatch.setattr(envio.urllib.request, "urlopen", falso)
    assert envio.enviar_metricas(CONFIG, []) is False
    assert len(tentativas) == 1


def test_falha_nao_levanta_excecao(monkeypatch, sem_espera):
    def falso(pedido, timeout):
        raise OSError("timeout")

    monkeypatch.setattr(envio.urllib.request, "urlopen", falso)
    assert envio.enviar_logs(CONFIG, []) is False
