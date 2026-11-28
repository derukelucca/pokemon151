import json
import logging
import time
import urllib.error
import urllib.request
from typing import Any

from observabilidade.config import ConfigDatadog

logger = logging.getLogger("observabilidade")

TENTATIVAS = 3
TIMEOUT_S = 5
PAUSA_BASE_S = 1.0
TIPO_GAUGE = 3


def enviar_logs(config: ConfigDatadog, registros: list[dict[str, Any]]) -> bool:
    return _post(config, config.url_logs, registros)


def enviar_metricas(config: ConfigDatadog, series: list[dict[str, Any]]) -> bool:
    return _post(config, f"{config.url_base}/api/v2/series", {"series": series})


def metrica(nome: str, valor: float, timestamp: int, tags: list[str]) -> dict[str, Any]:
    return {
        "metric": f"colecao151.{nome}",
        "type": TIPO_GAUGE,
        "points": [{"timestamp": timestamp, "value": float(valor)}],
        "tags": tags,
    }


def _post(config: ConfigDatadog, url: str, corpo: Any) -> bool:
    dados = json.dumps(corpo).encode("utf-8")
    cabecalhos = {"Content-Type": "application/json", "DD-API-KEY": config.api_key}
    for tentativa in range(1, TENTATIVAS + 1):
        pedido = urllib.request.Request(url, data=dados, headers=cabecalhos, method="POST")
        try:
            with urllib.request.urlopen(pedido, timeout=TIMEOUT_S) as resposta:
                return 200 <= resposta.status < 300
        except urllib.error.HTTPError as erro:
            if erro.code < 500 and erro.code != 429:
                logger.warning("Datadog recusou o envio (HTTP %s): %s", erro.code, url)
                return False
            motivo = f"HTTP {erro.code}"
        except OSError as erro:
            motivo = str(erro)
        if tentativa < TENTATIVAS:
            time.sleep(PAUSA_BASE_S * tentativa)
    logger.warning("Falha ao enviar ao Datadog após %s tentativas (%s)", TENTATIVAS, motivo)
    return False
