import io
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

from silver.escrita import SCHEMAS

logger = logging.getLogger("gold")

PADRAO_SILVER = re.compile(r"^silver/(?P<tabela>[^/]+)/group_id=(?P<grupo>\d+)/")
TABELAS_SILVER = tuple(SCHEMAS)


@dataclass(frozen=True)
class Arquivo:
    tabela: str
    caminho: str
    conteudo: bytes


@dataclass
class Selecao:
    aceitos: dict[str, list[str]] = field(default_factory=dict)
    ignorados: list[tuple[str, str]] = field(default_factory=list)


def _assinatura(schema: pa.Schema) -> list[tuple[str, str]]:
    return [(campo.name, str(campo.type)) for campo in schema]


def _atende_contrato(schema: pa.Schema, tabela: str) -> bool:
    presentes = set(_assinatura(schema))
    return all(coluna in presentes for coluna in _assinatura_esperada(tabela))


def _assinatura_esperada(tabela: str) -> list[tuple[str, str]]:
    return _assinatura(SCHEMAS[tabela])


def listar_local(raiz: Path) -> list[Arquivo]:
    arquivos = []
    for caminho in sorted((raiz / "silver").glob("*/group_id=*/**/*.parquet")):
        relativo = caminho.relative_to(raiz).as_posix()
        casamento = PADRAO_SILVER.match(relativo)
        if casamento is None or casamento["tabela"] not in TABELAS_SILVER:
            continue
        arquivos.append(
            Arquivo(casamento["tabela"], caminho.resolve().as_posix(), caminho.read_bytes())
        )
    return arquivos


def listar_s3(s3: Any, bucket: str) -> list[Arquivo]:
    paginador = s3.get_paginator("list_objects_v2")
    arquivos = []
    for pagina in paginador.paginate(Bucket=bucket, Prefix="silver/"):
        for objeto in pagina.get("Contents", []):
            chave = objeto["Key"]
            casamento = PADRAO_SILVER.match(chave)
            if (
                not chave.endswith(".parquet")
                or casamento is None
                or casamento["tabela"] not in TABELAS_SILVER
            ):
                continue
            conteudo = s3.get_object(Bucket=bucket, Key=chave)["Body"].read()
            arquivos.append(Arquivo(casamento["tabela"], f"s3://{bucket}/{chave}", conteudo))
    return arquivos


def selecionar(arquivos: list[Arquivo]) -> Selecao:
    selecao = Selecao()
    for arquivo in sorted(arquivos, key=lambda a: a.caminho):
        schema = pq.read_schema(io.BytesIO(arquivo.conteudo))
        if not _atende_contrato(schema, arquivo.tabela):
            motivo = "schema diferente do contrato da silver"
            selecao.ignorados.append((arquivo.caminho, motivo))
            logger.warning("Arquivo ignorado: %s (%s)", arquivo.caminho, motivo)
            continue
        selecao.aceitos.setdefault(arquivo.tabela, []).append(arquivo.caminho)
    return selecao
