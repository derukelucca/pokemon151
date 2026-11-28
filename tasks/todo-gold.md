# Tarefas: módulo `gold`

Spec: `specs/SPEC-gold.md` · Plano: `tasks/plan-gold.md`

- [x] **G1 Scaffold e dependência**
  - Acceptance: `duckdb` está no `pyproject.toml` e no `uv.lock`; pacote `gold/` importável; `uv run pytest` continua passando.
  - Verify: `uv run python -c "import gold, duckdb; print(duckdb.__version__)"`
  - Files: `pyproject.toml`, `uv.lock`, `gold/__init__.py`

- [x] **G2 Conexão e entrada com checagem de schema**
  - Acceptance: a entrada lista os Parquets `silver/<tabela>/group_id=*/...` de todas as coleções; cada arquivo é comparado com o schema esperado; arquivo de schema diferente fica de fora e o nome aparece no log; teste com um arquivo de schema errado.
  - Verify: `uv run pytest tests/unit/test_gold_entrada.py`
  - Files: `gold/conexao.py`, `gold/entrada.py`, `tests/unit/test_gold_entrada.py`

- [x] **G3 Dimensões**
  - Acceptance: `dim_colecao` tem `serie` pelo prefixo do nome (SV → Scarlet & Violet, ME → Mega Evolution, outro → Outra); `dim_produto` tem `categoria_selado` preenchida para todo selado, pelas categorias aprovadas; `dim_data` e `dim_acabamento` existem.
  - Verify: `uv run pytest tests/unit/test_gold_dimensoes.py`
  - Files: `gold/consultas.py`, `tests/unit/test_gold_dimensoes.py`

- [x] **G4 Fato de câmbio**
  - Acceptance: uma linha por dia de calendário; PTAX de compra e venda do dia útil mais próximo anterior ou igual; CDI zero em dia sem taxa; `data_ptax` registra o boletim usado.
  - Verify: `uv run pytest tests/unit/test_gold_cambio.py`
  - Files: `gold/consultas.py`, `tests/unit/test_gold_cambio.py`

- [x] **G5 Fato de preço com ASOF**
  - Acceptance: `market_price_brl` usa a cotação de venda do dia D ou do dia útil anterior; nunca cotação posterior; `market_price` nulo resulta em nulo; semana de 09/10 a 13/10 confere com a conta à mão; decomposição fecha dentro de 1e-9.
  - Verify: `uv run pytest tests/unit/test_gold_preco.py`
  - Files: `gold/consultas.py`, `tests/unit/test_gold_preco.py`

- [x] **G6 Escrita e CLI**
  - Acceptance: `uv run python -m gold --origem ./dados_silver --destino ./dados_gold` gera as seis tabelas com tipos fixos; sem argumentos, lê a silver do bucket; o log traz quantas coleções entraram e quantos arquivos foram ignorados.
  - Verify: `uv run pytest tests/unit/test_gold_main.py`
  - Files: `gold/escrita.py`, `gold/__main__.py`, `tests/unit/test_gold_main.py`

- [x] **G7 Integração com a silver real**
  - Acceptance: a partir de `./dados_silver` (silver da 151), a gold gera as seis tabelas; a segunda execução gera arquivos idênticos; a decomposição cambial fecha para os produtos com preço nos dois dias.
  - Verify: `uv run pytest -m integration tests/integration/test_gold_real.py`
  - Files: `tests/integration/test_gold_real.py`

- [x] **G8 Workflow, ADR e README**
  - Acceptance: `coleta.yml` roda `uv run python -m gold` depois da silver, com `if: always()`; ADR 004 registra a escolha de DuckDB, o ASOF e a regra de schema; README tem o comando da gold.
  - Verify: YAML válido e revisão do ADR e do README
  - Files: `.github/workflows/coleta.yml`, `README.md`, `docs/adr-004-gold.md`

- [ ] **G9 Gold de hoje**
  - Acceptance: depois de uma execução real do workflow, as seis tabelas existem em `gold/group_id=23237/` no bucket. Fica pendente junto com a S9.
  - Verify: listagem do prefixo no bucket e log do run
  - Files: nenhum

Ordem: G1 → G2 → G3 → G4 → G5 → G6 → G7 → G8 → G9
