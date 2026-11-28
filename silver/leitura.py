import re
from collections import defaultdict
from collections.abc import Iterable
from datetime import date
from pathlib import Path
from typing import Any

from coleta.config import GROUP_ID
from silver.transformar import Entrada

PADRAO_CHAVE = re.compile(
    r"^raw/(?P<fonte>[^/]+)/group_id=(?P<grupo>\d+)/data=(?P<data>\d{4}-\d{2}-\d{2})/(?P<arquivo>[^/]+)$"
)
NOMES = {
    "tcgplayer/groups.json": "groups",
    "tcgplayer/products.json": "products",
    "tcgplayer/prices.json": "prices",
    "bcb_ptax/cotacao.json": "ptax",
    "bcb_cdi/cdi.json": "cdi",
}


def interpretar_chave(chave: str) -> tuple[str, date] | None:
    casamento = PADRAO_CHAVE.match(chave)
    if casamento is None or int(casamento["grupo"]) != GROUP_ID:
        return None
    nome = NOMES.get(f"{casamento['fonte']}/{casamento['arquivo']}")
    if nome is None:
        return None
    return nome, date.fromisoformat(casamento["data"])


def agrupar(itens: Iterable[tuple[str, bytes]]) -> dict[str, list[Entrada]]:
    grupos: dict[str, list[Entrada]] = defaultdict(list)
    for chave, conteudo in itens:
        interpretado = interpretar_chave(chave)
        if interpretado is None:
            continue
        nome, data = interpretado
        grupos[nome].append((data, chave, conteudo))
    return dict(grupos)


def ler_local(raiz: Path) -> dict[str, list[Entrada]]:
    itens = (
        (arquivo.relative_to(raiz).as_posix(), arquivo.read_bytes())
        for arquivo in sorted(raiz.glob("raw/**/*.json"))
    )
    return agrupar(itens)


def ler_s3(s3: Any, bucket: str) -> dict[str, list[Entrada]]:
    paginador = s3.get_paginator("list_objects_v2")
    itens = []
    for pagina in paginador.paginate(Bucket=bucket, Prefix="raw/"):
        for objeto in pagina.get("Contents", []):
            chave = objeto["Key"]
            if interpretar_chave(chave) is None:
                continue
            corpo = s3.get_object(Bucket=bucket, Key=chave)["Body"].read()
            itens.append((chave, corpo))
    return agrupar(itens)
