from datetime import date, timedelta

from coleta.http import ClienteHTTP

URL_PTAX = (
    "https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata"
    "/CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)"
)
URL_CDI = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados"
DIAS_JANELA_CDI = 7


def data_ptax(data: date) -> str:
    return data.strftime("%m-%d-%Y")


def data_cdi(data: date) -> str:
    return data.strftime("%d/%m/%Y")


def janela_cdi(data: date) -> tuple[date, date]:
    return data - timedelta(days=DIAS_JANELA_CDI), data


def buscar_ptax(cliente: ClienteHTTP, data: date) -> bytes:
    params = {
        "@moeda": "'USD'",
        "@dataCotacao": f"'{data_ptax(data)}'",
        "$format": "json",
    }
    return cliente.get(URL_PTAX, params=params).content


def buscar_cdi(cliente: ClienteHTTP, data: date) -> bytes:
    inicio, fim = janela_cdi(data)
    params = {
        "formato": "json",
        "dataInicial": data_cdi(inicio),
        "dataFinal": data_cdi(fim),
    }
    return cliente.get(URL_CDI, params=params).content
