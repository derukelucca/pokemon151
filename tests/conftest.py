import pytest


@pytest.fixture(autouse=True)
def sem_envio_ao_datadog(monkeypatch):
    monkeypatch.delenv("DD_API_KEY", raising=False)
    monkeypatch.delenv("DD_APP_KEY", raising=False)
