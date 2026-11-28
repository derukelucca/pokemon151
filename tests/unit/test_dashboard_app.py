import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).parents[2] / "dashboard" / "app.py"
MENSAGEM = "Dados insuficientes"


def test_sem_dados_mostra_as_secoes_com_mensagem_e_nao_quebra(tmp_path: Path, monkeypatch):
    vazio = tmp_path / "nao_existe"
    monkeypatch.setattr(sys, "argv", ["app.py", "--origem", str(vazio), "--carteira", str(vazio)])
    at = AppTest.from_file(str(APP), default_timeout=120)
    at.run()
    assert not at.exception
    assert not at.error
    assert len(at.subheader) == 7
    assert any(MENSAGEM in i.value for i in at.info)
