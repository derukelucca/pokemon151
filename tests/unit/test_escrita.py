import io
from datetime import date, datetime

import pyarrow.parquet as pq

from silver.escrita import SCHEMAS, serializar
from silver.modelos import CambioSilver, CdiSilver, ColecaoSilver, PrecoSilver, ProdutoSilver

CHAVE = "raw/x/group_id=23237/data=2026-11-27/arquivo.json"


def _ler(conteudo: bytes):
    return pq.read_table(io.BytesIO(conteudo))


def _preco(dia, product_id, market):
    return PrecoSilver(
        data=dia,
        product_id=product_id,
        group_id=23237,
        acabamento="Normal",
        market_price=market,
        low_price=None,
        mid_price=None,
        high_price=None,
        moeda="USD",
        fonte="tcgplayer",
        chave_raw=CHAVE,
    )


def test_schemas_tem_os_tipos_do_contrato():
    assert SCHEMAS["colecao"].field("group_id").type == "int32"
    assert SCHEMAS["colecao"].field("data_lancamento").type == "date32[day]"
    assert SCHEMAS["produto"].field("product_id").type == "int32"
    assert SCHEMAS["preco_diario"].field("market_price").type == "double"
    assert SCHEMAS["preco_diario"].field("data").type == "date32[day]"
    assert SCHEMAS["cambio_diario"].field("data_hora_cotacao").type == "timestamp[us]"
    assert SCHEMAS["cdi_diario"].field("taxa_dia").type == "double"


def test_colecao_grava_no_caminho_do_contrato_e_le_de_volta():
    colecao = ColecaoSilver(
        group_id=23237,
        nome="SV: Scarlet & Violet 151",
        sigla="MEW",
        data_lancamento=date(2023, 9, 22),
        responsavel="De Lucca",
    )
    ((caminho, conteudo),) = serializar("colecao", [colecao]).items()
    assert caminho == "silver/colecao/group_id=23237/colecao.parquet"
    tabela = _ler(conteudo)
    assert tabela.schema.equals(SCHEMAS["colecao"])
    assert tabela.column("nome").to_pylist() == ["SV: Scarlet & Violet 151"]


def test_preco_diario_particiona_por_dia():
    registros = [_preco(date(2026, 11, 27), 1, 2.0), _preco(date(2026, 11, 28), 1, 2.5)]
    arquivos = serializar("preco_diario", registros)
    assert set(arquivos) == {
        "silver/preco_diario/group_id=23237/data=2026-11-27/preco.parquet",
        "silver/preco_diario/group_id=23237/data=2026-11-28/preco.parquet",
    }


def test_nulo_continua_nulo_no_parquet():
    ((_, conteudo),) = serializar("preco_diario", [_preco(date(2026, 11, 27), 1, None)]).items()
    tabela = _ler(conteudo)
    assert tabela.column("market_price").to_pylist() == [None]
    assert tabela.column("low_price").to_pylist() == [None]


def test_cambio_e_cdi_tem_schema_do_contrato():
    cambio = CambioSilver(
        data=date(2026, 11, 27),
        cotacao_compra=5.0,
        cotacao_venda=5.1,
        data_hora_cotacao=datetime(2026, 11, 27, 13, 0),
        boletim="Fechamento PTAX",
        chave_raw=CHAVE,
    )
    cdi = CdiSilver(data=date(2026, 11, 26), taxa_dia=0.050788, chave_raw=CHAVE)
    ((caminho_cambio, conteudo_cambio),) = serializar("cambio_diario", [cambio]).items()
    ((caminho_cdi, conteudo_cdi),) = serializar("cdi_diario", [cdi]).items()
    assert caminho_cambio == "silver/cambio_diario/group_id=23237/cambio.parquet"
    assert caminho_cdi == "silver/cdi_diario/group_id=23237/cdi.parquet"
    assert _ler(conteudo_cambio).schema.equals(SCHEMAS["cambio_diario"])
    assert _ler(conteudo_cdi).schema.equals(SCHEMAS["cdi_diario"])


def test_tabela_vazia_mantem_o_schema():
    ((_, conteudo),) = serializar("produto", []).items()
    tabela = _ler(conteudo)
    assert tabela.num_rows == 0
    assert tabela.schema.equals(SCHEMAS["produto"])


def test_mesma_entrada_gera_bytes_identicos():
    produto = ProdutoSilver(
        product_id=1,
        group_id=23237,
        nome="151 Booster Pack",
        tipo_produto="selado",
        raridade=None,
        numero=None,
        image_url=None,
        url=None,
    )
    assert serializar("produto", [produto]) == serializar("produto", [produto])
