from dataclasses import dataclass


@dataclass(frozen=True)
class Rejeicao:
    tabela: str
    chave: str
    campo: str
    valor: str | None
    motivo: str
