import httpx
import pytest
import respx

from coleta.http import ESPERA_BASE_SEGUNDOS, USER_AGENT, ClienteHTTP

URL = "https://example.test/dados"


class Relogio:
    def __init__(self) -> None:
        self.agora = 0.0
        self.esperas: list[float] = []

    def __call__(self) -> float:
        return self.agora

    def dormir(self, segundos: float) -> None:
        self.esperas.append(segundos)
        self.agora += segundos


@pytest.fixture
def relogio():
    return Relogio()


@pytest.fixture
def cliente(relogio):
    c = ClienteHTTP(relogio=relogio, dormir=relogio.dormir)
    yield c
    c.fechar()


@respx.mock
def test_envia_user_agent_proprio(cliente):
    rota = respx.get(URL).mock(return_value=httpx.Response(200, json={}))
    cliente.get(URL)
    assert rota.calls.last.request.headers["user-agent"] == USER_AGENT == "colecao-151/1.0"


@respx.mock
def test_pausa_minima_entre_chamadas(cliente, relogio):
    respx.get(URL).mock(return_value=httpx.Response(200, json={}))
    cliente.get(URL)
    cliente.get(URL)
    assert relogio.esperas == [pytest.approx(0.1)]


@respx.mock
def test_5xx_e_repetido_com_espera_exponencial(cliente, relogio):
    rota = respx.get(URL).mock(
        side_effect=[
            httpx.Response(500),
            httpx.Response(503),
            httpx.Response(200, json={"ok": True}),
        ]
    )
    resposta = cliente.get(URL)
    assert resposta.json() == {"ok": True}
    assert rota.call_count == 3
    assert relogio.esperas[-2:] == [
        pytest.approx(ESPERA_BASE_SEGUNDOS),
        pytest.approx(ESPERA_BASE_SEGUNDOS * 2),
    ]


@respx.mock
def test_5xx_depois_de_tres_tentativas_levanta_erro(cliente):
    rota = respx.get(URL).mock(return_value=httpx.Response(500))
    with pytest.raises(httpx.HTTPStatusError):
        cliente.get(URL)
    assert rota.call_count == 3


@respx.mock
def test_4xx_nao_e_repetido(cliente, relogio):
    rota = respx.get(URL).mock(return_value=httpx.Response(404))
    with pytest.raises(httpx.HTTPStatusError):
        cliente.get(URL)
    assert rota.call_count == 1
    assert relogio.esperas == []


@respx.mock
def test_erro_de_rede_e_repetido(cliente):
    rota = respx.get(URL).mock(
        side_effect=[httpx.ConnectError("queda"), httpx.Response(200, json={})]
    )
    assert cliente.get(URL).status_code == 200
    assert rota.call_count == 2
