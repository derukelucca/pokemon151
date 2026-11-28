import pytest

from coleta.config import carregar_s3

AMBIENTE_COMPLETO = {
    "S3_ENDPOINT": "https://lake-aulas-mackenzie.afonsolelis.tech",
    "S3_ACCESS_KEY": "turma-mackenzie",
    "S3_SECRET_KEY": "segredo",
    "S3_REGION": "us-east-1",
    "S3_BUCKET": "tcg",
}


def test_carrega_todas_as_variaveis():
    config = carregar_s3(AMBIENTE_COMPLETO)
    assert config.endpoint == "https://lake-aulas-mackenzie.afonsolelis.tech"
    assert config.access_key == "turma-mackenzie"
    assert config.secret_key == "segredo"
    assert config.region == "us-east-1"
    assert config.bucket == "tcg"


def test_variavel_ausente_gera_erro_com_o_nome():
    ambiente = {k: v for k, v in AMBIENTE_COMPLETO.items() if k != "S3_SECRET_KEY"}
    with pytest.raises(ValueError, match="S3_SECRET_KEY"):
        carregar_s3(ambiente)


def test_variavel_vazia_conta_como_ausente():
    ambiente = {**AMBIENTE_COMPLETO, "S3_BUCKET": ""}
    with pytest.raises(ValueError, match="S3_BUCKET"):
        carregar_s3(ambiente)
