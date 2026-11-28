# Tarefas: módulo `carteira`

Spec: `specs/SPEC-carteira.md` · ADR: `docs/adr-005-carteiras.md` · Plano: `tasks/plan-carteira.md`

- [x] **C1 Scaffold do pacote `carteira/`**
  - Acceptance: pacote importável; `uv run pytest` continua passando; nenhuma dependência nova.
  - Verify: `uv run python -c "import carteira"`
  - Files: `carteira/__init__.py`

- [x] **C2 Montagem das cinco carteiras em D1**
  - Acceptance: `PPP` compra exatamente Psyduck (175/165), Poliwhirl (176/165) e Pikachu (173/165) IR, 1 unidade cada, total R$ 718,26; `selado` compra 1 Booster Bundle (R$ 892,15); `cesta_raras` pega as 10 cartas de maior `market_price` de D1 e aplica R$ 100 em cada, em unidades inteiras; `dolar` converte R$ 1.000 pela PTAX de venda de D1; `cdi` começa com R$ 1.000. Acrescentar dias posteriores não muda a montagem.
  - Verify: `uv run pytest tests/unit/test_carteira_montagem.py`
  - Files: `carteira/montagem.py`, `tests/unit/test_carteira_montagem.py`

- [x] **C3 Avaliação diária com caixa em CDI**
  - Acceptance: valor de liquidação = unidades × `market_price` × (1 − 15%) × PTAX de compra do dia, mais caixa; caixa rende CDI só em dia útil, com juros compostos; `dolar` vale a PTAX de compra do dia; preço ausente usa o último observado e marca o dia.
  - Verify: `uv run pytest tests/unit/test_carteira_avaliacao.py`
  - Files: `carteira/avaliacao.py`, `tests/unit/test_carteira_avaliacao.py`

- [x] **C4 Métricas do desafio**
  - Acceptance: retorno acumulado, excesso sobre CDI, perda máxima e dias com preço carregado, para cada carteira; perda máxima confere com uma queda sintética conhecida; resultado com e sem a taxa de venda.
  - Verify: `uv run pytest tests/unit/test_carteira_metricas.py`
  - Files: `carteira/metricas.py`, `tests/unit/test_carteira_metricas.py`

- [x] **C5 Escrita e CLI**
  - Acceptance: `uv run python -m carteira --origem ./dados_gold --destino ./dados_carteira` grava `gold_turma/carteira/group_id=23237/carteira.parquet` com o schema do contrato; uma linha por carteira por dia; sem argumentos, lê a gold do bucket.
  - Verify: `uv run pytest tests/unit/test_carteira_main.py`
  - Files: `carteira/escrita.py`, `carteira/__main__.py`, `tests/unit/test_carteira_main.py`

- [x] **C6 Integração com a gold real**
  - Acceptance: a partir de `./dados_gold`, a carteira gera uma linha por carteira por dia; a segunda execução gera arquivos idênticos; a montagem de `PPP` e `selado` bate com os valores de D1.
  - Verify: `uv run pytest -m integration tests/integration/test_carteira_real.py`
  - Files: `tests/integration/test_carteira_real.py`

- [x] **C7 Workflow, ADR e README**
  - Acceptance: `coleta.yml` roda `uv run python -m carteira` depois da gold, com `if: always()`; ADR 006 registra a avaliação, o caixa em CDI e a taxa de venda; README tem o comando da carteira e o aviso sobre o nome `PPP`.
  - Verify: YAML válido e revisão do ADR e do README
  - Files: `.github/workflows/coleta.yml`, `README.md`, `docs/adr-006-avaliacao-carteira.md`

- [ ] **C8 Carteira de hoje**
  - Acceptance: depois de uma execução real do workflow, a carteira existe no bucket em `gold_turma/carteira/group_id=23237/`. Fica pendente junto com S9 e G9.
  - Verify: listagem do prefixo no bucket e log do run
  - Files: nenhum

Ordem: C1 → C2 → C3 → C4 → C5 → C6 → C7 → C8
