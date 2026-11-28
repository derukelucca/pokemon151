import time

import boto3
import pytest
from botocore.config import Config
from botocore.exceptions import EndpointConnectionError
from testcontainers.core.container import DockerContainer

from coleta.storage import GRAVADO, JA_EXISTE, existe, gravar_se_ausente

pytestmark = pytest.mark.integration

BUCKET = "tcg"
CHAVE = "raw/tcgplayer/group_id=23237/data=2026-11-28/products.json"
IMAGEM_RUSTFS = "rustfs/rustfs:latest"
PORTA = 9000
ACESSO = "teste-acesso"
SEGREDO = "teste-segredo-123"


@pytest.fixture(scope="module")
def endpoint():
    container = (
        DockerContainer(IMAGEM_RUSTFS)
        .with_exposed_ports(PORTA)
        .with_env("RUSTFS_ACCESS_KEY", ACESSO)
        .with_env("RUSTFS_SECRET_KEY", SEGREDO)
        .with_env("RUSTFS_VOLUMES", "/data")
    )
    container.start()
    try:
        yield f"http://{container.get_container_host_ip()}:{container.get_exposed_port(PORTA)}"
    finally:
        container.stop()


@pytest.fixture
def s3(endpoint):
    cliente = boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=ACESSO,
        aws_secret_access_key=SEGREDO,
        region_name="us-east-1",
        config=Config(s3={"addressing_style": "path"}),
    )
    _esperar_servidor(cliente)
    cliente.create_bucket(Bucket=BUCKET)
    yield cliente
    for objeto in cliente.list_objects_v2(Bucket=BUCKET).get("Contents", []):
        cliente.delete_object(Bucket=BUCKET, Key=objeto["Key"])
    cliente.delete_bucket(Bucket=BUCKET)


def _esperar_servidor(cliente, limite_s: float = 60.0) -> None:
    fim = time.monotonic() + limite_s
    while True:
        try:
            cliente.list_buckets()
            return
        except EndpointConnectionError:
            if time.monotonic() > fim:
                raise
            time.sleep(1)


def test_gravacao_nao_sobrescreve_no_servidor_s3(s3):
    assert not existe(s3, BUCKET, CHAVE)
    assert gravar_se_ausente(s3, BUCKET, CHAVE, b'{"v": 1}') == GRAVADO
    assert existe(s3, BUCKET, CHAVE)
    assert gravar_se_ausente(s3, BUCKET, CHAVE, b'{"v": 2}') == JA_EXISTE
    corpo = s3.get_object(Bucket=BUCKET, Key=CHAVE)["Body"].read()
    assert corpo == b'{"v": 1}'
