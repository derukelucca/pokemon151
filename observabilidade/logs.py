import json
import logging
import os
import sys
import uuid
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

from observabilidade.contexto import contexto_execucao

SERVICO = "colecao151"
MARCA = "_observabilidade"


class FormatadorJson(logging.Formatter):
    def __init__(self, etapa: str, execucao_id: str, contexto: Mapping[str, str]):
        super().__init__()
        self.etapa = etapa
        self.execucao_id = execucao_id
        self.contexto = dict(contexto)

    def registro(self, record: logging.LogRecord) -> dict[str, Any]:
        tags = {**self.contexto, "etapa": self.etapa}
        return {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "nivel": record.levelname.lower(),
            "message": record.getMessage(),
            "logger": record.name,
            "service": SERVICO,
            "etapa": self.etapa,
            "execucao_id": self.execucao_id,
            **self.contexto,
            "ddtags": ",".join(f"{chave}:{valor}" for chave, valor in tags.items()),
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


def configurar_logs(
    etapa: str,
    execucao_id: str | None = None,
    contexto: Mapping[str, str] | None = None,
) -> ColetorLogs:
    execucao_id = execucao_id or uuid.uuid4().hex
    if contexto is None:
        contexto = contexto_execucao(os.environ)
    formatador = FormatadorJson(etapa, execucao_id, contexto)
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
