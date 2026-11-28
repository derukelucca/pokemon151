from coleta.config import GROUP_ID
from coleta.http import ClienteHTTP

BASE_TCGCSV = "https://tcgcsv.com/tcgplayer/3"


def url_grupos() -> str:
    return f"{BASE_TCGCSV}/groups"


def url_produtos(group_id: int = GROUP_ID) -> str:
    return f"{BASE_TCGCSV}/{group_id}/products"


def url_precos(group_id: int = GROUP_ID) -> str:
    return f"{BASE_TCGCSV}/{group_id}/prices"


def buscar_grupos(cliente: ClienteHTTP) -> bytes:
    return cliente.get(url_grupos()).content


def buscar_produtos(cliente: ClienteHTTP) -> bytes:
    return cliente.get(url_produtos()).content


def buscar_precos(cliente: ClienteHTTP) -> bytes:
    return cliente.get(url_precos()).content
