from observabilidade.config import SITE_PADRAO, carregar_datadog


def test_sem_chave_fica_desligado():
    assert carregar_datadog({}) is None


def test_chave_vazia_fica_desligado():
    assert carregar_datadog({"DD_API_KEY": ""}) is None


def test_com_chave_usa_site_padrao_us1():
    config = carregar_datadog({"DD_API_KEY": "abc"})
    assert config is not None
    assert config.api_key == "abc"
    assert config.site == SITE_PADRAO == "datadoghq.com"


def test_site_informado_e_respeitado():
    config = carregar_datadog({"DD_API_KEY": "abc", "DD_SITE": "datadoghq.eu"})
    assert config.url_logs == "https://http-intake.logs.datadoghq.eu/api/v2/logs"
    assert config.url_base == "https://api.datadoghq.eu"


def test_le_do_ambiente_do_processo(monkeypatch):
    monkeypatch.delenv("DD_API_KEY", raising=False)
    assert carregar_datadog() is None
