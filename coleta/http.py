import time
from collections.abc import Callable

import httpx

USER_AGENT = "colecao-151/1.0"
PAUSA_SEGUNDOS = 0.1
TENTATIVAS = 3
ESPERA_BASE_SEGUNDOS = 1.0
TIMEOUT_SEGUNDOS = 30.0


class ClienteHTTP:
    def __init__(
        self,
        *,
        user_agent: str = USER_AGENT,
        pausa: float = PAUSA_SEGUNDOS,
        tentativas: int = TENTATIVAS,
        espera_base: float = ESPERA_BASE_SEGUNDOS,
        relogio: Callable[[], float] = time.monotonic,
        dormir: Callable[[float], None] = time.sleep,
    ) -> None:
        self._http = httpx.Client(
            headers={"User-Agent": user_agent},
            timeout=TIMEOUT_SEGUNDOS,
            follow_redirects=True,
        )
        self._pausa = pausa
        self._tentativas = tentativas
        self._espera_base = espera_base
        self._relogio = relogio
        self._dormir = dormir
        self._ultima_chamada: float | None = None

    def get(self, url: str, params: dict[str, str] | None = None) -> httpx.Response:
        for tentativa in range(1, self._tentativas):
            try:
                return self._get_uma_vez(url, params)
            except httpx.HTTPStatusError as erro:
                if erro.response.status_code < 500:
                    raise
            except httpx.TransportError:
                pass
            self._dormir(self._espera_base * 2 ** (tentativa - 1))
        return self._get_uma_vez(url, params)

    def fechar(self) -> None:
        self._http.close()

    def _get_uma_vez(self, url: str, params: dict[str, str] | None) -> httpx.Response:
        self._aguardar_pausa()
        resposta = self._http.get(url, params=params)
        resposta.raise_for_status()
        return resposta

    def _aguardar_pausa(self) -> None:
        if self._ultima_chamada is not None:
            decorrido = self._relogio() - self._ultima_chamada
            if decorrido < self._pausa:
                self._dormir(self._pausa - decorrido)
        self._ultima_chamada = self._relogio()
