import argparse
import logging
from collections.abc import Callable
from datetime import UTC, date, datetime
from functools import partial
from pathlib import Path

from coleta import bcb, tcgcsv
from coleta.config import carregar_s3
from coleta.http import ClienteHTTP
from coleta.keys import chaves_do_dia, data_do_job
from coleta.local import existe_local, gravar_local_se_ausente
from coleta.storage import GRAVADO, JA_EXISTE, criar_cliente, existe, gravar_se_ausente
from observabilidade.config import carregar_datadog
from observabilidade.execucao import Observacao, observar
from observabilidade.logs import configurar_logs

FALHOU = "falhou"
STATUS = (GRAVADO, JA_EXISTE, FALHOU)

logger = logging.getLogger("coleta")

FONTES: dict[str, Callable[[ClienteHTTP, date], bytes]] = {
    "tcgplayer/groups.json": lambda cliente, _data: tcgcsv.buscar_grupos(cliente),
    "tcgplayer/products.json": lambda cliente, _data: tcgcsv.buscar_produtos(cliente),
    "tcgplayer/prices.json": lambda cliente, _data: tcgcsv.buscar_precos(cliente),
    "bcb_ptax/cotacao.json": bcb.buscar_ptax,
    "bcb_cdi/cdi.json": bcb.buscar_cdi,
}

Existe = Callable[[str], bool]
Gravar = Callable[[str, bytes], str]


def coletar_chave(
    existe_fn: Existe,
    gravar_fn: Gravar,
    chave: str,
    buscar: Callable[[ClienteHTTP, date], bytes],
    cliente: ClienteHTTP,
    data: date,
) -> str:
    if existe_fn(chave):
        return JA_EXISTE
    return gravar_fn(chave, buscar(cliente, data))


def executar(
    data: date, cliente: ClienteHTTP, existe_fn: Existe, gravar_fn: Gravar
) -> dict[str, str]:
    chaves = chaves_do_dia(data)
    resultados = {}
    for nome, buscar in FONTES.items():
        chave = chaves[nome]
        try:
            resultados[nome] = coletar_chave(existe_fn, gravar_fn, chave, buscar, cliente, data)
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
    parser.add_argument(
        "--destino",
        help="Pasta local para gravar no lugar do bucket. Não exige variáveis S3_*.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    coletor = configurar_logs("coleta")
    with observar("coleta", data_do_job(), carregar_datadog(), coletor) as obs:
        obs.codigo = _executar(argv, obs)
        return obs.codigo


def _executar(argv: list[str] | None, obs: Observacao) -> int:
    args = _ler_argumentos(argv)
    data = args.data or data_do_job()
    obs.data = data
    agora_utc = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")
    logger.info("Coleta iniciada em %s UTC para a data %s", agora_utc, data.isoformat())

    if args.destino:
        raiz = Path(args.destino)
        logger.info("Destino local: %s", raiz.resolve())
        existe_fn: Existe = partial(existe_local, raiz)
        gravar_fn: Gravar = partial(gravar_local_se_ausente, raiz)
    else:
        try:
            config = carregar_s3()
        except ValueError as erro:
            logger.error("%s", erro)
            return 2
        s3 = criar_cliente(config)
        existe_fn = partial(existe, s3, config.bucket)
        gravar_fn = partial(gravar_se_ausente, s3, config.bucket)

    cliente = ClienteHTTP()
    try:
        resultados = executar(data, cliente, existe_fn, gravar_fn)
    finally:
        cliente.fechar()

    contagem = {status: list(resultados.values()).count(status) for status in STATUS}
    logger.info(
        "Resumo: gravado=%d ja_existe=%d falhou=%d",
        contagem[GRAVADO],
        contagem[JA_EXISTE],
        contagem[FALHOU],
    )
    obs.metricas.update(
        fontes_gravadas=contagem[GRAVADO],
        fontes_ja_existiam=contagem[JA_EXISTE],
        fontes_falharam=contagem[FALHOU],
        ptax_recebida=float(resultados["bcb_ptax/cotacao.json"] != FALHOU),
        cdi_recebido=float(resultados["bcb_cdi/cdi.json"] != FALHOU),
    )
    return 1 if contagem[FALHOU] else 0


if __name__ == "__main__":
    raise SystemExit(main())
