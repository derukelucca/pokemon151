import logging
import time
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from observabilidade.config import ConfigDatadog
from observabilidade.envio import enviar_logs, enviar_metricas, metrica
from observabilidade.logs import ColetorLogs

GROUP_ID = 23237
OK = "ok"
FALHA = "falha"

logger = logging.getLogger("observabilidade")


@dataclass
class Observacao:
    etapa: str
    data: date
    codigo: int = 0
    metricas: dict[str, float] = field(default_factory=dict)


@contextmanager
def observar(
    etapa: str,
    data: date,
    config: ConfigDatadog | None = None,
    coletor: ColetorLogs | None = None,
) -> Iterator[Observacao]:
    obs = Observacao(etapa=etapa, data=data)
    inicio = time.monotonic()
    try:
        yield obs
    except BaseException:
        obs.codigo = 1
        raise
    finally:
        duracao = round(time.monotonic() - inicio, 3)
        status = OK if obs.codigo == 0 else FALHA
        if config is not None:
            _enviar(config, obs, status, duracao, coletor)


def evento_execucao(
    obs: Observacao,
    status: str,
    duracao: float,
    execucao_id: str,
    contexto: Mapping[str, str],
) -> dict[str, Any]:
    tags = {**contexto, "etapa": obs.etapa, "resultado": status}
    return {
        "message": f"execução {obs.etapa} {status}",
        "evento": "execucao",
        "resultado": status,
        "etapa": obs.etapa,
        "duracao_s": duracao,
        "data_referencia": obs.data.isoformat(),
        "execucao_id": execucao_id,
        "service": "colecao151",
        "ddsource": "python",
        **contexto,
        "ddtags": ",".join(f"{chave}:{valor}" for chave, valor in tags.items()),
    }


def _enviar(
    config: ConfigDatadog,
    obs: Observacao,
    status: str,
    duracao: float,
    coletor: ColetorLogs | None,
) -> None:
    execucao_id = coletor.formatador.execucao_id if coletor else ""
    contexto = config.contexto
    registros = list(coletor.registros) if coletor else []
    registros.append(evento_execucao(obs, status, duracao, execucao_id, contexto))
    enviar_logs(config, registros)

    agora = int(time.time())
    tags = [
        f"etapa:{obs.etapa}",
        f"group_id:{GROUP_ID}",
        f"data:{obs.data.isoformat()}",
        f"env:{contexto.get('env', 'dev')}",
        f"origem:{contexto.get('origem', 'local')}",
    ]
    tags_resultado = [*tags, f"resultado:{status}"]
    series = [metrica(nome, valor, agora, tags) for nome, valor in obs.metricas.items()]
    series.append(metrica("duracao_s", duracao, agora, tags_resultado))
    series.append(metrica("execucao", 1, agora, tags_resultado))
    enviar_metricas(config, series)
