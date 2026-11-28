import argparse
import logging
from collections.abc import Callable
from datetime import UTC, date, datetime

from botocore.client import BaseClient

from coleta import bcb, tcgcsv
from coleta.config import carregar_s3
from coleta.http import ClienteHTTP
from coleta.keys import chaves_do_dia, data_do_job
from coleta.storage import GRAVADO, JA_EXISTE, criar_cliente, existe, gravar_se_ausente

FALHOU = "falhou"
STATUS = (GRAVADO, JA_EXISTE, FALHOU)

logger = logging.getLogger("coleta")

FONTES: dict[str, Callable[[ClienteHTTP, date], bytes]] = {
    "tcgplayer/products.json": lambda cliente, _data: tcgcsv.buscar_produtos(cliente),
    "tcgplayer/prices.json": lambda cliente, _data: tcgcsv.buscar_precos(cliente),
    "bcb_ptax/cotacao.json": bcb.buscar_ptax,
    "bcb_cdi/cdi.json": bcb.buscar_cdi,
}


def coletar_chave(
    s3: BaseClient,
    bucket: str,
    chave: str,
    buscar: Callable[[ClienteHTTP, date], bytes],
    cliente: ClienteHTTP,
    data: date,
) -> str:
    if existe(s3, bucket, chave):
        return JA_EXISTE
    return gravar_se_ausente(s3, bucket, chave, buscar(cliente, data))


def executar(data: date, s3: BaseClient, bucket: str, cliente: ClienteHTTP) -> dict[str, str]:
    chaves = chaves_do_dia(data)
    resultados = {}
    for nome, buscar in FONTES.items():
        chave = chaves[nome]
        try:
            resultados[nome] = coletar_chave(s3, bucket, chave, buscar, cliente, data)
        except Exception:
            logger.exception("Falha ao coletar %s", nome)
            resultados[nome] = FALHOU
        logger.info("%s -> %s (%s)", nome, resultados[nome], chave)
    return resultados


def _ler_argumentos(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="coleta", description="Coleta diária da coleção 151")
    parser.add_argument(
        "--data",
        type=date.fromisoformat,
        help="Data do job no formato AAAA-MM-DD. Padrão: hoje em Brasília.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = _ler_argumentos(argv)
    data = args.data or data_do_job()
    agora_utc = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")
    logger.info("Coleta iniciada em %s UTC para a data %s", agora_utc, data.isoformat())

    try:
        config = carregar_s3()
    except ValueError as erro:
        logger.error("%s", erro)
        return 2

    s3 = criar_cliente(config)
    cliente = ClienteHTTP()
    try:
        resultados = executar(data, s3, config.bucket, cliente)
    finally:
        cliente.fechar()

    contagem = {status: list(resultados.values()).count(status) for status in STATUS}
    logger.info(
        "Resumo: gravado=%d ja_existe=%d falhou=%d",
        contagem[GRAVADO],
        contagem[JA_EXISTE],
        contagem[FALHOU],
    )
    return 1 if contagem[FALHOU] else 0


if __name__ == "__main__":
    raise SystemExit(main())
