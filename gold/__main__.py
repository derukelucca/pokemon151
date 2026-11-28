import argparse
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

import boto3
import duckdb
from botocore.config import Config

from coleta.config import ConfigS3, carregar_s3
from coleta.keys import data_do_job
from gold.conexao import conectar
from gold.consultas import ORDEM_GOLD, construir, registrar_silver
from gold.entrada import listar_local, listar_s3, selecionar
from gold.escrita import serializar_gold
from observabilidade.config import carregar_datadog
from observabilidade.execucao import Observacao, observar
from observabilidade.logs import configurar_logs

logger = logging.getLogger("gold")


def _gravador_local(raiz: Path) -> Callable[[dict[str, bytes]], None]:
    def gravar(arquivos: dict[str, bytes]) -> None:
        for caminho, conteudo in arquivos.items():
            destino = raiz / caminho
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(conteudo)

    return gravar


def _gravador_s3(s3: Any, bucket: str) -> Callable[[dict[str, bytes]], None]:
    def gravar(arquivos: dict[str, bytes]) -> None:
        for caminho, conteudo in arquivos.items():
            s3.put_object(Bucket=bucket, Key=caminho, Body=conteudo)

    return gravar


def _ler_argumentos(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="gold", description="Reconstrói a gold da coleção 151")
    parser.add_argument("--origem", help="Pasta local com silver/. Padrão: silver do bucket S3.")
    parser.add_argument("--destino", help="Pasta local para a gold. Padrão: bucket S3.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    coletor = configurar_logs("gold")
    with observar("gold", data_do_job(), carregar_datadog(), coletor) as obs:
        obs.codigo = _executar(argv, obs)
        return obs.codigo


def _executar(argv: list[str] | None, obs: Observacao) -> int:
    args = _ler_argumentos(argv)

    config: ConfigS3 | None = None
    s3: Any = None
    if not (args.origem and args.destino):
        try:
            config = carregar_s3()
        except ValueError as erro:
            logger.error("%s", erro)
            return 2
        s3 = boto3.client(
            "s3",
            endpoint_url=config.endpoint,
            region_name=config.region,
            aws_access_key_id=config.access_key,
            aws_secret_access_key=config.secret_key,
            config=Config(s3={"addressing_style": "path"}),
        )

    if args.origem:
        arquivos = listar_local(Path(args.origem))
    else:
        assert config is not None and s3 is not None
        arquivos = listar_s3(s3, config.bucket)

    selecao = selecionar(arquivos)
    logger.info(
        "Silver lida: %d arquivos aceitos, %d ignorados, %d coleções",
        sum(len(c) for c in selecao.aceitos.values()),
        len(selecao.ignorados),
        len(selecao.aceitos.get("colecao", [])),
    )

    con: duckdb.DuckDBPyConnection = conectar(config)
    registrar_silver(con, selecao.aceitos)
    tabelas = construir(con)
    arquivos_gold = serializar_gold(tabelas)

    if args.destino:
        _gravador_local(Path(args.destino))(arquivos_gold)
    else:
        assert config is not None and s3 is not None
        _gravador_s3(s3, config.bucket)(arquivos_gold)

    for nome in ORDEM_GOLD:
        logger.info("%s: linhas=%d", nome, tabelas[nome].num_rows)
        obs.metricas[f"linhas_{nome}"] = tabelas[nome].num_rows
    obs.metricas["arquivos_ignorados"] = len(selecao.ignorados)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
