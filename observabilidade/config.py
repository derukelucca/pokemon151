import os
from collections.abc import Mapping
from dataclasses import dataclass, field

from observabilidade.contexto import contexto_execucao

SITE_PADRAO = "datadoghq.com"


@dataclass(frozen=True)
class ConfigDatadog:
    api_key: str
    site: str
    contexto: dict[str, str] = field(default_factory=dict)

    @property
    def url_base(self) -> str:
        return f"https://api.{self.site}"

    @property
    def url_logs(self) -> str:
        return f"https://http-intake.logs.{self.site}/api/v2/logs"


def carregar_datadog(ambiente: Mapping[str, str] | None = None) -> ConfigDatadog | None:
    if ambiente is None:
        ambiente = os.environ
    chave = ambiente.get("DD_API_KEY")
    if not chave:
        return None
    return ConfigDatadog(
        api_key=chave,
        site=ambiente.get("DD_SITE") or SITE_PADRAO,
        contexto=contexto_execucao(ambiente),
    )
