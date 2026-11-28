import json
import logging
import sys
import uuid
from datetime import UTC, datetime
from typing import Any

SERVICO = "colecao151"
MARCA = "_observabilidade"


class FormatadorJson(logging.Formatter):
    def __init__(self, etapa: str, execucao_id: str):
        super().__init__()
        self.etapa = etapa
        self.execucao_id = execucao_id

    def registro(self, record: logging.LogRecord) -> dict[str, Any]:
        return {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "nivel": record.levelname.lower(),
            "message": record.getMessage(),
            "logger": record.name,
            "service": SERVICO,
            "etapa": self.etapa,
            "execucao_id": self.execucao_id,
        }

    def format(self, record: logging.LogRecord) -> str:
        return json.dumps(self.registro(record), ensure_ascii=False)


class ColetorLogs(logging.Handler):
    def __init__(self, formatador: FormatadorJson):
        super().__init__(level=logging.INFO)
        self.formatador = formatador
        self.registros: list[dict[str, Any]] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.registros.append(self.formatador.registro(record))


def configurar_logs(etapa: str, execucao_id: str | None = None) -> ColetorLogs:
    execucao_id = execucao_id or uuid.uuid4().hex
    formatador = FormatadorJson(etapa, execucao_id)
    raiz = logging.getLogger()
    raiz.setLevel(logging.INFO)
    for antigo in [h for h in raiz.handlers if getattr(h, MARCA, False)]:
        raiz.removeHandler(antigo)

    saida = logging.StreamHandler(sys.stdout)
    saida.setFormatter(formatador)
    coletor = ColetorLogs(formatador)
    for handler in (saida, coletor):
        setattr(handler, MARCA, True)
        raiz.addHandler(handler)
    return coletor
