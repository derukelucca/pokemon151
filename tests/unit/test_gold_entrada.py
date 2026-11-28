import io
import logging
from datetime import date
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from gold.entrada import listar_local, selecionar
from silver.escrita import SCHEMAS, serializar
from silver.modelos import ColecaoSilver


def _colecao(group_id: int) -> ColecaoSilver:
    return ColecaoSilver(
        group_id=group_id,
        nome=f"SV: Teste {group_id}",
        sigla="TST",
        data_lancamento=date(2024, 1, 1),
        responsavel="De Lucca",
    )


def _gravar(raiz: Path, arquivos: dict[str, bytes]) -> None:
    for caminho, conteudo in arquivos.items():
        destino = raiz / caminho
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(conteudo)


def test_aceita_silver_de_varias_colecoes(tmp_path: Path):
    _gravar(tmp_path, serializar("colecao", [_colecao(23237)]))
    ((_, conteudo),) = serializar("colecao", [_colecao(24269)]).items()
    _gravar(tmp_path, {"silver/colecao/group_id=24269/colecao.parquet": conteudo})
    selecao = selecionar(listar_local(tmp_path))
    assert len(selecao.aceitos["colecao"]) == 2
    assert selecao.ignorados == []


def test_arquivo_com_schema_errado_fica_de_fora_e_aparece_no_log(tmp_path: Path, caplog):
    _gravar(tmp_path, serializar("colecao", [_colecao(23237)]))
    schema_errado = pa.schema([("group_id", pa.string()), ("nome", pa.string())])
    tabela = pa.Table.from_pylist([{"group_id": "1", "nome": "x"}], schema=schema_errado)
    destino = tmp_path / "silver/colecao/group_id=99999/colecao.parquet"
    destino.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(tabela, destino)

    with caplog.at_level(logging.WARNING, logger="gold"):
        selecao = selecionar(listar_local(tmp_path))

    assert len(selecao.aceitos["colecao"]) == 1
    assert len(selecao.ignorados) == 1
    assert "schema diferente" in selecao.ignorados[0][1]
    assert any("Arquivo ignorado" in registro.message for registro in caplog.records)


def test_quarentena_da_silver_e_ignorada(tmp_path: Path):
    _gravar(tmp_path, serializar("colecao", [_colecao(23237)]))
    quarentena = tmp_path / "silver/quarentena/group_id=24269/quarentena.parquet"
    quarentena.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.table({"tabela": ["produto"]}), quarentena)
    selecao = selecionar(listar_local(tmp_path))
    assert set(selecao.aceitos) == {"colecao"}
    assert "quarentena" not in selecao.aceitos


def test_esquema_de_referencia_vem_da_silver():
    assert SCHEMAS["colecao"].names[0] == "group_id"


def test_colunas_extras_do_contrato_sao_aceitas(tmp_path: Path):
    _gravar(tmp_path, serializar("colecao", [_colecao(23237)]))
    ((_, conteudo),) = serializar("colecao", [_colecao(24269)]).items()
    tabela = pq.read_table(io.BytesIO(conteudo)).append_column("coluna_extra", pa.array([1.0]))
    destino = tmp_path / "silver/colecao/group_id=24269/colecao.parquet"
    destino.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(tabela, destino)
    selecao = selecionar(listar_local(tmp_path))
    assert len(selecao.aceitos["colecao"]) == 2
    assert selecao.ignorados == []
