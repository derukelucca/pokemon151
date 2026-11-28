from coleta.config import ConfigS3
from gold import conexao


class ConexaoFalsa:
    def __init__(self):
        self.comandos: list[str] = []

    def sql(self, comando: str):
        self.comandos.append(comando)
        return self


def _config(endpoint: str) -> ConfigS3:
    return ConfigS3(
        endpoint=endpoint,
        access_key="chave",
        secret_key="segredo",
        region="us-east-1",
        bucket="tcg",
    )


def test_sem_config_devolve_conexao_local_sem_extensao(monkeypatch):
    falsa = ConexaoFalsa()
    monkeypatch.setattr(conexao.duckdb, "connect", lambda: falsa)
    assert conexao.conectar(None) is falsa
    assert falsa.comandos == []


def test_com_https_configura_s3_com_ssl(monkeypatch):
    falsa = ConexaoFalsa()
    monkeypatch.setattr(conexao.duckdb, "connect", lambda: falsa)
    conexao.conectar(_config("https://lake.exemplo.com"))
    assert "INSTALL httpfs" in falsa.comandos
    assert "SET s3_endpoint = 'lake.exemplo.com'" in falsa.comandos
    assert "SET s3_use_ssl = true" in falsa.comandos
    assert "SET s3_url_style = 'path'" in falsa.comandos
    assert "SET s3_region = 'us-east-1'" in falsa.comandos


def test_com_http_desliga_ssl(monkeypatch):
    falsa = ConexaoFalsa()
    monkeypatch.setattr(conexao.duckdb, "connect", lambda: falsa)
    conexao.conectar(_config("http://localhost:9000"))
    assert "SET s3_endpoint = 'localhost:9000'" in falsa.comandos
    assert "SET s3_use_ssl = false" in falsa.comandos
