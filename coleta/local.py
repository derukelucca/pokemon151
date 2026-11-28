import os
from pathlib import Path

from coleta.storage import GRAVADO, JA_EXISTE


def caminho_local(raiz: Path, chave: str) -> Path:
    return raiz.joinpath(*chave.split("/"))


def existe_local(raiz: Path, chave: str) -> bool:
    return caminho_local(raiz, chave).exists()


def gravar_local_se_ausente(raiz: Path, chave: str, corpo: bytes) -> str:
    caminho = caminho_local(raiz, chave)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_name(caminho.name + ".tmp")
    temporario.write_bytes(corpo)
    try:
        os.link(temporario, caminho)
    except FileExistsError:
        return JA_EXISTE
    finally:
        temporario.unlink()
    return GRAVADO
