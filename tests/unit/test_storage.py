from unittest.mock import patch

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from coleta.storage import GRAVADO, JA_EXISTE, existe, gravar_se_ausente

BUCKET = "tcg"
CHAVE = "raw/tcgplayer/group_id=23237/data=2026-11-28/products.json"


@pytest.fixture
def s3():
    with mock_aws():
        cliente = boto3.client(
            "s3",
            region_name="us-east-1",
            aws_access_key_id="teste",
            aws_secret_access_key="teste",
        )
        cliente.create_bucket(Bucket=BUCKET)
        yield cliente


def test_existe_falso_para_chave_ausente(s3):
    assert existe(s3, BUCKET, CHAVE) is False


def test_gravar_se_ausente_grava_corpo_original(s3):
    corpo = b'{"products": [{"productId": 1}]}'
    assert gravar_se_ausente(s3, BUCKET, CHAVE, corpo) == GRAVADO
    assert existe(s3, BUCKET, CHAVE) is True
    lido = s3.get_object(Bucket=BUCKET, Key=CHAVE)["Body"].read()
    assert lido == corpo


def test_segunda_gravacao_no_mesmo_dia_nao_sobrescreve(s3):
    original = b'{"versao": 1}'
    gravar_se_ausente(s3, BUCKET, CHAVE, original)
    assert gravar_se_ausente(s3, BUCKET, CHAVE, b'{"versao": 2}') == JA_EXISTE
    lido = s3.get_object(Bucket=BUCKET, Key=CHAVE)["Body"].read()
    assert lido == original


def test_segunda_gravacao_nao_envia_put(s3):
    gravar_se_ausente(s3, BUCKET, CHAVE, b"{}")
    with patch.object(s3, "put_object") as put:
        gravar_se_ausente(s3, BUCKET, CHAVE, b"{}")
    put.assert_not_called()


def test_nunca_apaga_objeto(s3):
    with patch.object(s3, "delete_object") as apagar:
        gravar_se_ausente(s3, BUCKET, CHAVE, b"{}")
        gravar_se_ausente(s3, BUCKET, CHAVE, b"{}")
    apagar.assert_not_called()


def test_erro_diferente_de_ausente_propaga(s3):
    erro = ClientError({"Error": {"Code": "AccessDenied"}}, "HeadObject")
    with patch.object(s3, "head_object", side_effect=erro), pytest.raises(ClientError):
        existe(s3, BUCKET, CHAVE)
