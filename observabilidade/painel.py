import argparse
import json
import logging
import os
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from observabilidade.config import SITE_PADRAO

DEFINICOES = Path(__file__).parent / "definicoes"
TAG_PROJETO = "projeto:colecao151"

logger = logging.getLogger("observabilidade")


class ErroPainel(Exception):
    pass


@dataclass(frozen=True)
class CredenciaisApp:
    api_key: str
    app_key: str
    site: str


def carregar_credenciais(ambiente: Mapping[str, str]) -> CredenciaisApp:
    ausentes = [nome for nome in ("DD_API_KEY", "DD_APP_KEY") if not ambiente.get(nome)]
    if ausentes:
        raise ErroPainel(f"Variáveis ausentes: {', '.join(ausentes)}")
    return CredenciaisApp(
        api_key=ambiente["DD_API_KEY"],
        app_key=ambiente["DD_APP_KEY"],
        site=ambiente.get("DD_SITE") or SITE_PADRAO,
    )


Transporte = Callable[[urllib.request.Request, int], Any]


class ClienteApi:
    def __init__(self, credenciais: CredenciaisApp, transporte: Transporte | None = None):
        self.credenciais = credenciais
        self.transporte = transporte or urllib.request.urlopen

    def requisitar(self, metodo: str, caminho: str, corpo: Any = None) -> Any:
        url = f"https://api.{self.credenciais.site}{caminho}"
        dados = json.dumps(corpo).encode("utf-8") if corpo is not None else None
        cabecalhos = {
            "Content-Type": "application/json",
            "DD-API-KEY": self.credenciais.api_key,
            "DD-APPLICATION-KEY": self.credenciais.app_key,
        }
        pedido = urllib.request.Request(url, data=dados, headers=cabecalhos, method=metodo)
        try:
            with self.transporte(pedido, timeout=15) as resposta:
                conteudo = resposta.read()
        except urllib.error.HTTPError as erro:
            detalhe = erro.read().decode("utf-8", errors="replace")[:300]
            raise ErroPainel(f"{metodo} {caminho} recusado (HTTP {erro.code}): {detalhe}") from erro
        return json.loads(conteudo) if conteudo else None


def carregar_definicoes(pasta: Path = DEFINICOES) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    dashboard = json.loads((pasta / "dashboard.json").read_text(encoding="utf-8"))
    monitores = json.loads((pasta / "monitores.json").read_text(encoding="utf-8"))
    return dashboard, monitores


def sincronizar_dashboard(cliente: ClienteApi, definicao: dict[str, Any]) -> str:
    existentes = cliente.requisitar("GET", "/api/v1/dashboard") or {}
    for item in existentes.get("dashboards", []):
        if item.get("title") == definicao["title"]:
            cliente.requisitar("PUT", f"/api/v1/dashboard/{item['id']}", definicao)
            return "atualizado"
    cliente.requisitar("POST", "/api/v1/dashboard", definicao)
    return "criado"


def sincronizar_monitores(cliente: ClienteApi, definicoes: list[dict[str, Any]]) -> list[str]:
    existentes = cliente.requisitar("GET", f"/api/v1/monitor?monitor_tags={TAG_PROJETO}") or []
    por_nome = {m["name"]: m["id"] for m in existentes}
    resultados = []
    for definicao in definicoes:
        corpo = {**definicao, "tags": [TAG_PROJETO]}
        if definicao["name"] in por_nome:
            cliente.requisitar("PUT", f"/api/v1/monitor/{por_nome[definicao['name']]}", corpo)
            resultados.append(f"{definicao['name']}: atualizado")
        else:
            cliente.requisitar("POST", "/api/v1/monitor", corpo)
            resultados.append(f"{definicao['name']}: criado")
    return resultados


def _ler_argumentos(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="observabilidade.painel", description="Cria ou atualiza o painel e os monitores"
    )
    parser.add_argument("--definicoes", type=Path, default=DEFINICOES)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None, ambiente: Mapping[str, str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    args = _ler_argumentos(argv)
    try:
        credenciais = carregar_credenciais(ambiente if ambiente is not None else os.environ)
        cliente = ClienteApi(credenciais)
        dashboard, monitores = carregar_definicoes(args.definicoes)
        logger.info("Dashboard: %s", sincronizar_dashboard(cliente, dashboard))
        for linha in sincronizar_monitores(cliente, monitores):
            logger.info("Monitor %s", linha)
    except (ErroPainel, OSError, json.JSONDecodeError) as erro:
        logger.error("%s", erro)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
