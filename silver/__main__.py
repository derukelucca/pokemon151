import argparse
import json
import logging
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path
from typing import Any

import boto3
from botocore.config import Config

from coleta.config import GROUP_ID, carregar_s3
from coleta.keys import data_do_job
from observabilidade.config import carregar_datadog
from observabilidade.execucao import Observacao, observar
from observabilidade.logs import configurar_logs
from silver.escrita import serializar
from silver.leitura import ler_local, ler_s3
from silver.modelos import PrecoSilver, ProdutoSilver
from silver.quarentena import Rejeicao
from silver.transformar import (
    Entrada,
    Resultado,
    transformar_cambio,
    transformar_cdi,
    transformar_colecao,
    transformar_precos,
    transformar_produtos,
)

logger = logging.getLogger("silver")
TABELAS = ("colecao", "produto", "preco_diario", "cambio_diario", "cdi_diario")


def reconstruir(entradas: dict[str, list[Entrada]]) -> dict[str, Resultado]:
    grupos = sorted(entradas.get("groups", []), key=lambda e: e[0])
    if grupos:
        colecao = transformar_colecao(grupos[-1][2], grupos[-1][1])
    else:
        colecao = Resultado("colecao")
        colecao.rejeitados.append(
            Rejeicao("colecao", "-", "groups", None, "groups.json ausente no raw")
        )
    produto = transformar_produtos(entradas.get("products", []))
    preco = transformar_precos(entradas.get("prices", []))
    ids_produto = {p.product_id for p in produto.validos if isinstance(p, ProdutoSilver)}
    precos_validos = [
        p for p in preco.validos if isinstance(p, PrecoSilver) and p.product_id in ids_produto
    ]
    preco.excluidos += len(preco.validos) - len(precos_validos)
    preco.validos = precos_validos
    return {
        "colecao": colecao,
        "produto": produto,
        "preco_diario": preco,
        "cambio_diario": transformar_cambio(entradas.get("ptax", [])),
        "cdi_diario": transformar_cdi(entradas.get("cdi", [])),
    }


def _data_da_chave(chave: str) -> str:
    for parte in chave.split("/"):
        if parte.startswith("data="):
            return parte.removeprefix("data=")
    return "sem_data"


def quarentena(resultados: dict[str, Resultado]) -> dict[str, bytes]:
    arquivos: dict[str, bytes] = {}
    for tabela, resultado in resultados.items():
        por_dia: dict[str, list[dict[str, Any]]] = {}
        for rejeicao in resultado.rejeitados:
            dia = _data_da_chave(rejeicao.chave)
            por_dia.setdefault(dia, []).append(asdict(rejeicao))
        for dia, registros in sorted(por_dia.items()):
            caminho = f"quarentena/silver/{tabela}/group_id={GROUP_ID}/data={dia}/registros.json"
            arquivos[caminho] = json.dumps(registros, ensure_ascii=False, indent=2).encode("utf-8")
    return arquivos


def gravar_local(raiz: Path) -> Callable[[dict[str, bytes]], None]:
    def gravar(arquivos: dict[str, bytes]) -> None:
        for caminho, conteudo in arquivos.items():
            destino = raiz / caminho
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(conteudo)

    return gravar


def gravar_s3(s3: Any, bucket: str) -> Callable[[dict[str, bytes]], None]:
    def gravar(arquivos: dict[str, bytes]) -> None:
        for caminho, conteudo in arquivos.items():
            s3.put_object(Bucket=bucket, Key=caminho, Body=conteudo)

    return gravar


def _ler_argumentos(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="silver", description="Reconstrói a silver da coleção 151"
    )
    parser.add_argument("--origem", help="Pasta local com o raw/. Padrão: bucket S3.")
    parser.add_argument("--destino", help="Pasta local para a silver. Padrão: bucket S3.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    coletor = configurar_logs("silver")
    with observar("silver", data_do_job(), carregar_datadog(), coletor) as obs:
        obs.codigo = _executar(argv, obs)
        return obs.codigo


def _executar(argv: list[str] | None, obs: Observacao) -> int:
    args = _ler_argumentos(argv)

    try:
        config = carregar_s3() if not (args.origem and args.destino) else None
    except ValueError as erro:
        logger.error("%s", erro)
        return 2

    if config is not None:
        s3 = boto3.client(
            "s3",
            endpoint_url=config.endpoint,
            region_name=config.region,
            aws_access_key_id=config.access_key,
            aws_secret_access_key=config.secret_key,
            config=Config(s3={"addressing_style": "path"}),
        )

    entradas = ler_local(Path(args.origem)) if args.origem else ler_s3(s3, config.bucket)
    resultados = reconstruir(entradas)

    arquivos: dict[str, bytes] = {}
    for tabela in TABELAS:
        arquivos.update(serializar(tabela, resultados[tabela].validos))
    arquivos.update(quarentena(resultados))

    gravador = gravar_local(Path(args.destino)) if args.destino else gravar_s3(s3, config.bucket)
    gravador(arquivos)

    for tabela in TABELAS:
        resultado = resultados[tabela]
        logger.info(
            "%s: validos=%d quarentena=%d excluidos=%d",
            tabela,
            len(resultado.validos),
            len(resultado.rejeitados),
            resultado.excluidos,
        )
        for divergencia in resultado.divergencias:
            logger.warning("%s divergência: %s", tabela, divergencia)
    obs.metricas.update(
        validos_produto=len(resultados["produto"].validos),
        validos_preco=len(resultados["preco_diario"].validos),
        validos_cambio=len(resultados["cambio_diario"].validos),
        validos_cdi=len(resultados["cdi_diario"].validos),
        quarentena=sum(len(r.rejeitados) for r in resultados.values()),
        excluidos=sum(r.excluidos for r in resultados.values()),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
