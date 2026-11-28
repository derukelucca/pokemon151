import boto3
from botocore.client import BaseClient
from botocore.config import Config
from botocore.exceptions import ClientError

from coleta.config import ConfigS3

GRAVADO = "gravado"
JA_EXISTE = "ja_existe"
CODIGOS_AUSENTE = ("404", "NoSuchKey", "NotFound")


def criar_cliente(config: ConfigS3) -> BaseClient:
    return boto3.client(
        "s3",
        endpoint_url=config.endpoint,
        aws_access_key_id=config.access_key,
        aws_secret_access_key=config.secret_key,
        region_name=config.region,
        config=Config(s3={"addressing_style": "path"}),
    )


def existe(s3: BaseClient, bucket: str, chave: str) -> bool:
    try:
        s3.head_object(Bucket=bucket, Key=chave)
    except ClientError as erro:
        if erro.response["Error"]["Code"] in CODIGOS_AUSENTE:
            return False
        raise
    return True


def gravar_se_ausente(s3: BaseClient, bucket: str, chave: str, corpo: bytes) -> str:
    if existe(s3, bucket, chave):
        return JA_EXISTE
    s3.put_object(Bucket=bucket, Key=chave, Body=corpo, ContentType="application/json")
    return GRAVADO
