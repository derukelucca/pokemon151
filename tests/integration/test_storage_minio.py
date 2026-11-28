import boto3
import pytest
from botocore.config import Config
from testcontainers.minio import MinioContainer

from coleta.storage import GRAVADO, JA_EXISTE, existe, gravar_se_ausente

pytestmark = pytest.mark.integration

BUCKET = "tcg"
CHAVE = "raw/tcgplayer/group_id=23237/data=2026-11-28/products.json"
IMAGEM_MINIO = "minio/minio:RELEASE.2025-04-22T22-12-26Z"


@pytest.fixture(scope="module")
def minio():
    container = MinioContainer(IMAGEM_MINIO)
    container.start()
    yield container
    container.stop()


@pytest.fixture
def s3(minio):
    config = minio.get_config()
    cliente = boto3.client(
        "s3",
        endpoint_url=f"http://{config['endpoint']}",
        aws_access_key_id=config["access_key"],
        aws_secret_access_key=config["secret_key"],
        region_name="us-east-1",
        config=Config(s3={"addressing_style": "path"}),
    )
    cliente.create_bucket(Bucket=BUCKET)
    yield cliente
    for objeto in cliente.list_objects_v2(Bucket=BUCKET).get("Contents", []):
        cliente.delete_object(Bucket=BUCKET, Key=objeto["Key"])
    cliente.delete_bucket(Bucket=BUCKET)


def test_gravacao_nao_sobrescreve_no_minio(s3):
    assert not existe(s3, BUCKET, CHAVE)
    assert gravar_se_ausente(s3, BUCKET, CHAVE, b'{"v": 1}') == GRAVADO
    assert existe(s3, BUCKET, CHAVE)
    assert gravar_se_ausente(s3, BUCKET, CHAVE, b'{"v": 2}') == JA_EXISTE
    corpo = s3.get_object(Bucket=BUCKET, Key=CHAVE)["Body"].read()
    assert corpo == b'{"v": 1}'
