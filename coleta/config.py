import os
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta, timezone

GROUP_ID = 23237
FUSO_BRASILIA = timezone(timedelta(hours=-3))
VARIAVEIS_S3 = ("S3_ENDPOINT", "S3_ACCESS_KEY", "S3_SECRET_KEY", "S3_REGION", "S3_BUCKET")


@dataclass(frozen=True)
class ConfigS3:
    endpoint: str
    access_key: str
    secret_key: str
    region: str
    bucket: str


def carregar_s3(ambiente: Mapping[str, str] | None = None) -> ConfigS3:
    if ambiente is None:
        ambiente = os.environ
    ausentes = [nome for nome in VARIAVEIS_S3 if not ambiente.get(nome)]
    if ausentes:
        raise ValueError(f"Variáveis S3 ausentes: {', '.join(ausentes)}")
    return ConfigS3(
        endpoint=ambiente["S3_ENDPOINT"],
        access_key=ambiente["S3_ACCESS_KEY"],
        secret_key=ambiente["S3_SECRET_KEY"],
        region=ambiente["S3_REGION"],
        bucket=ambiente["S3_BUCKET"],
    )
