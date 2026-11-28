# Tarefas: módulo `silver`

Spec: `specs/SPEC-silver.md` · Delta: `specs/SPEC-coleta-grupos.md` · Plano: `tasks/plan-silver.md`

- [x] **S1 Coleta do `groups.json`**
  - Acceptance: `buscar_grupos` devolve a resposta original de `https://tcgcsv.com/tcgplayer/3/groups`; a chave `tcgplayer/groups.json` existe no layout da coleção; a execução grava cinco objetos; o segundo run não consulta o endpoint; os testes do coleta continuam passando.
  - Verify: `uv run pytest` (todos) e uma execução local com `--destino ./dados`
  - Files: `coleta/tcgcsv.py`, `coleta/keys.py`, `coleta/__main__.py`, `tests/unit/test_keys.py`, `tests/unit/test_main.py`, `tests/fixtures/tcgcsv_groups.json`

- [x] **S2 Scaffold e dependências**
  - Acceptance: `pydantic` e `pyarrow` estão no `pyproject.toml` e no `uv.lock`; pacote `silver/` importável; `uv run pytest` passa.
  - Verify: `uv run python -c "import silver, pydantic, pyarrow"`
  - Files: `pyproject.toml`, `uv.lock`, `silver/__init__.py`

- [x] **S3 Modelos Pydantic**
  - Acceptance: os cinco modelos aceitam as amostras reais; `tipo_produto` é `carta` com `Number`, `selado` quando o nome casa com a lista de inclusão, e o produto é excluído nos demais casos; acessórios e Code Cards não geram registro; `cdi` converte `valor` texto para número.
  - Verify: `uv run pytest tests/unit/test_modelos.py`
  - Files: `silver/modelos.py`, `tests/unit/test_modelos.py`

- [x] **S4 Transformação e quarentena**
  - Acceptance: cada fonte vira registros; cambio usa só `Fechamento PTAX`; `cdi_diario` usa a primeira publicação de cada dia e registra divergências no log; registro inválido vai para a quarentena com campo, valor e motivo; nulo continua nulo.
  - Verify: `uv run pytest tests/unit/test_transformar.py`
  - Files: `silver/transformar.py`, `silver/quarentena.py`, `tests/unit/test_transformar.py`

- [x] **S5 Escrita Parquet com schema fixo**
  - Acceptance: cada tabela é gravada no caminho do contrato, com schema pyarrow que bate com a tabela da spec; ao ler de volta, os tipos são idênticos.
  - Verify: `uv run pytest tests/unit/test_escrita.py`
  - Files: `silver/escrita.py`, `tests/unit/test_escrita.py`

- [x] **S6 Leitura e CLI com `--origem` e `--destino`**
  - Acceptance: `uv run python -m silver --origem ./dados --destino ./dados_silver` reconstrói as cinco tabelas; sem argumentos, lê o S3 com as variáveis `S3_*`; a reconstrução lê todo o raw disponível; o log traz a contagem de válidos e de quarentena por tabela.
  - Verify: `uv run pytest tests/unit/test_silver_main.py`
  - Files: `silver/leitura.py`, `silver/__main__.py`, `tests/unit/test_silver_main.py`

- [x] **S7 Integração com o raw real**
  - Acceptance: a partir de `dados/` com os dados reais, a silver gera as cinco tabelas; a segunda execução gera arquivos idênticos (mesmo hash); `cambio_diario` não tem linha em dias sem boletim; nenhum produto `Code Card` ou acessório aparece na `produto`.
  - Verify: `uv run pytest -m integration tests/integration/test_silver_real.py`
  - Files: `tests/integration/test_silver_real.py`

- [x] **S8 Workflow e documentação**
  - Acceptance: `coleta.yml` roda `uv run python -m silver` depois de `uv run python -m coleta`; README traz o comando da silver e a regra de selado; ADR 003 registra a classificação e a reconstrução completa.
  - Verify: YAML válido e revisão do ADR e do README
  - Files: `.github/workflows/coleta.yml`, `README.md`, `docs/adr-003-silver.md`

- [ ] **S9 Silver de hoje**
  - Acceptance: depois do primeiro run com sucesso no GitHub Actions, as cinco tabelas existem em `tcg/silver/` com `group_id=23237`; o log do run mostra as contagens.
  - Verify: listagem do prefixo no bucket e log do run
  - Files: nenhum

Ordem: S1 → S2 → S3 → S4 → S5 → S6 → S7 → S8 → S9
