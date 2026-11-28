from pathlib import Path

from coleta.local import caminho_local, existe_local, gravar_local_se_ausente
from coleta.storage import GRAVADO, JA_EXISTE

CHAVE = "raw/tcgplayer/group_id=23237/data=2026-11-27/products.json"


def test_caminho_usa_as_pastas_da_chave(tmp_path: Path):
    esperado = tmp_path / "raw" / "tcgplayer" / "group_id=23237" / "data=2026-11-27"
    assert caminho_local(tmp_path, CHAVE) == esperado / "products.json"


def test_existe_falso_antes_da_gravacao(tmp_path: Path):
    assert existe_local(tmp_path, CHAVE) is False


def test_grava_corpo_original_e_cria_pastas(tmp_path: Path):
    corpo = b'{"products": []}'
    assert gravar_local_se_ausente(tmp_path, CHAVE, corpo) == GRAVADO
    assert existe_local(tmp_path, CHAVE) is True
    assert caminho_local(tmp_path, CHAVE).read_bytes() == corpo


def test_segunda_gravacao_nao_sobrescreve(tmp_path: Path):
    gravar_local_se_ausente(tmp_path, CHAVE, b'{"versao": 1}')
    assert gravar_local_se_ausente(tmp_path, CHAVE, b'{"versao": 2}') == JA_EXISTE
    assert caminho_local(tmp_path, CHAVE).read_bytes() == b'{"versao": 1}'


def test_nao_deixa_arquivo_temporario(tmp_path: Path):
    gravar_local_se_ausente(tmp_path, CHAVE, b"{}")
    gravar_local_se_ausente(tmp_path, CHAVE, b"{}")
    pasta = caminho_local(tmp_path, CHAVE).parent
    assert [arquivo.name for arquivo in pasta.iterdir()] == ["products.json"]
