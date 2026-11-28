from datetime import UTC, date, datetime

from coleta.config import GROUP_ID
from coleta.keys import chave_raw, chaves_do_dia, data_do_job


def test_group_id_da_colecao_151():
    assert GROUP_ID == 23237


def test_chave_raw_segue_o_contrato_da_turma():
    chave = chave_raw("tcgplayer", date(2026, 10, 24), "products.json")
    assert chave == "raw/tcgplayer/group_id=23237/data=2026-10-24/products.json"


def test_chaves_do_dia_tem_as_cinco_fontes():
    chaves = chaves_do_dia(date(2026, 11, 28))
    assert chaves == {
        "tcgplayer/groups.json": "raw/tcgplayer/group_id=23237/data=2026-11-28/groups.json",
        "tcgplayer/products.json": "raw/tcgplayer/group_id=23237/data=2026-11-28/products.json",
        "tcgplayer/prices.json": "raw/tcgplayer/group_id=23237/data=2026-11-28/prices.json",
        "bcb_ptax/cotacao.json": "raw/bcb_ptax/group_id=23237/data=2026-11-28/cotacao.json",
        "bcb_cdi/cdi.json": "raw/bcb_cdi/group_id=23237/data=2026-11-28/cdi.json",
    }


def test_data_do_job_usa_brasilia_e_nao_utc():
    antes_da_meia_noite_em_brasilia = datetime(2026, 11, 28, 2, 30, tzinfo=UTC)
    assert data_do_job(antes_da_meia_noite_em_brasilia) == date(2026, 11, 27)


def test_data_do_job_no_horario_de_coleta():
    coleta = datetime(2026, 11, 28, 21, 0, tzinfo=UTC)
    assert data_do_job(coleta) == date(2026, 11, 28)
