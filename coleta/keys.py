from datetime import UTC, date, datetime

from coleta.config import FUSO_BRASILIA, GROUP_ID

ARQUIVOS_DO_DIA = (
    ("tcgplayer", "groups.json"),
    ("tcgplayer", "products.json"),
    ("tcgplayer", "prices.json"),
    ("bcb_ptax", "cotacao.json"),
    ("bcb_cdi", "cdi.json"),
)


def data_do_job(agora: datetime | None = None) -> date:
    if agora is None:
        agora = datetime.now(UTC)
    return agora.astimezone(FUSO_BRASILIA).date()


def chave_raw(fonte: str, data: date, arquivo: str) -> str:
    return f"raw/{fonte}/group_id={GROUP_ID}/data={data.isoformat()}/{arquivo}"


def chaves_do_dia(data: date) -> dict[str, str]:
    return {
        f"{fonte}/{arquivo}": chave_raw(fonte, data, arquivo) for fonte, arquivo in ARQUIVOS_DO_DIA
    }
