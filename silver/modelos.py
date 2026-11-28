from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel

RESPONSAVEL = "De Lucca"
MOEDA = "USD"
FONTE = "tcgplayer"
BOLETIM = "Fechamento PTAX"

EXCLUIDOS_NOME = ("Case", "Binder", "Poster", "Code Card")
SELADOS_NOME = (
    "Booster Pack",
    "Booster Bundle",
    "Elite Trainer Box",
    "Mini Tin",
    "Ultra-Premium Collection",
    "Premium Collection",
    " ex Collection",
    "Costco",
    "Sam's Club",
)


def classificar_produto(nome: str, tem_numero: bool) -> Literal["carta", "selado"] | None:
    if any(trecho in nome for trecho in EXCLUIDOS_NOME):
        return None
    if tem_numero:
        return "carta"
    if any(trecho in nome for trecho in SELADOS_NOME):
        return "selado"
    return None


class ColecaoSilver(BaseModel):
    group_id: int
    nome: str
    sigla: str
    data_lancamento: date
    responsavel: str


class ProdutoSilver(BaseModel):
    product_id: int
    group_id: int
    nome: str
    tipo_produto: Literal["carta", "selado"]
    raridade: str | None
    numero: str | None
    image_url: str | None
    url: str | None


class PrecoSilver(BaseModel):
    data: date
    product_id: int
    group_id: int
    acabamento: str
    market_price: float | None
    low_price: float | None
    mid_price: float | None
    high_price: float | None
    moeda: Literal["USD"]
    fonte: Literal["tcgplayer"]
    chave_raw: str


class CambioSilver(BaseModel):
    data: date
    cotacao_compra: float
    cotacao_venda: float
    data_hora_cotacao: datetime
    boletim: Literal["Fechamento PTAX"]
    chave_raw: str


class CdiSilver(BaseModel):
    data: date
    taxa_dia: float
    chave_raw: str
