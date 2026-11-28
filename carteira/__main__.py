import argparse
import logging
from pathlib import Path
from typing import Any

import boto3
import duckdb
from botocore.config import Config

from carteira.calculo import calcular_carteiras
from carteira.entrada import ler_gold
from carteira.escrita import CAMINHO_CARTEIRA, serializar_carteira
from coleta.config import ConfigS3, carregar_s3
from coleta.keys import data_do_job
from gold.conexao import conectar
from observabilidade.config import carregar_datadog
from observabilidade.execucao import Observacao, observar
from observabilidade.logs import configurar_logs

logger = logging.getLogger("carteira")


def _ler_argumentos(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="carteira", description="Carteiras do desafio")
    parser.add_argument("--origem", help="Pasta local com gold/. Padrão: bucket S3.")
    parser.add_argument("--destino", help="Pasta local para a carteira. Padrão: bucket S3.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    coletor = configurar_logs("carteira")
    with observar("carteira", data_do_job(), carregar_datadog(), coletor) as obs:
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
        base = Path(args.origem).resolve().as_posix()
        con = duckdb.connect()
    else:
        assert config is not None
        base = f"s3://{config.bucket}"
        con = conectar(config)

    produtos, precos, cambio = ler_gold(con, base)
    linhas = calcular_carteiras(produtos, precos, cambio)
    arquivos = serializar_carteira(linhas)

    if args.destino:
        destino = Path(args.destino) / CAMINHO_CARTEIRA
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(arquivos[CAMINHO_CARTEIRA])
    else:
        assert config is not None and s3 is not None
        s3.put_object(Bucket=config.bucket, Key=CAMINHO_CARTEIRA, Body=arquivos[CAMINHO_CARTEIRA])

    ultimo = max(linha["data"] for linha in linhas)
    obs.metricas["linhas_carteira"] = len(linhas)
    obs.metricas["dias_preco_carregado_max"] = max(
        linha["dias_preco_carregado"] for linha in linhas if linha["data"] == ultimo
    )
    for linha in linhas:
        if linha["data"] == ultimo and linha["taxa_venda"] > 0:
            logger.info(
                "%s: valor=%.2f retorno=%.2f%% excesso_cdi=%.2f%% perda_max=%.2f%% carregado=%d",
                linha["carteira"],
                linha["valor_brl"],
                linha["retorno_acumulado"] * 100,
                linha["excesso_cdi"] * 100,
                linha["perda_maxima"] * 100,
                linha["dias_preco_carregado"],
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
