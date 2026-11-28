# Tarefas: módulo `dashboard`

Spec: `specs/SPEC-dashboard.md` · Plano: `tasks/plan-dashboard.md`

- [x] **D1 Scaffold e dependência**
  - Acceptance: `streamlit` está no `pyproject.toml` e no `uv.lock`; pacote `dashboard/` importável; `uv run pytest` continua passando.
  - Verify: `uv run python -c "import streamlit, dashboard; print(streamlit.__version__)"`
  - Files: `pyproject.toml`, `uv.lock`, `dashboard/__init__.py`

- [x] **D2 Leitura de gold e carteiras de todas as coleções**
  - Acceptance: lê `dim_produto`, `fato_preco_diario`, `fato_cambio_diario`, `dim_colecao` e `gold_turma/carteira/group_id=*/carteira.parquet` com `hive_partitioning=false`; funciona com pasta local e com S3; a coleção principal (23237) é identificada.
  - Verify: `uv run pytest tests/unit/test_dashboard_dados.py`
  - Files: `dashboard/dados.py`, `tests/unit/test_dashboard_dados.py`

- [x] **D3 Pergunta 1: variação e decomposição**
  - Acceptance: só cartas com pelo menos US$ 1 no primeiro dia; decomposição fecha dentro de 1e-9; dois rankings de dez; cartas `Code Card` ficam de fora; preço ausente não vira zero.
  - Verify: `uv run pytest tests/unit/test_dashboard_perguntas.py -k pergunta1`
  - Files: `dashboard/perguntas.py`, `tests/unit/test_dashboard_perguntas.py`

- [x] **D4 Perguntas 2 e 3: índices base 100**
  - Acceptance: pergunta 2 compara média dos selados com soma das cartas Double Rare em diante, base 100 no primeiro dia; pergunta 3 mostra o valor de cada coleção base 100, mais a PTAX base 100; a coleção 23237 é destacada.
  - Verify: `uv run pytest tests/unit/test_dashboard_perguntas.py -k "pergunta2 or pergunta3"`
  - Files: `dashboard/perguntas.py`, `tests/unit/test_dashboard_perguntas.py`

- [x] **D5 Perguntas 4 e 5**
  - Acceptance: pergunta 4 mostra a participação por raridade no último dia e o número de cartas que somam 80%; pergunta 5 usa cartas com pelo menos US$ 5, retorno e desvio-padrão dos retornos diários em reais.
  - Verify: `uv run pytest tests/unit/test_dashboard_perguntas.py -k "pergunta4 or pergunta5"`
  - Files: `dashboard/perguntas.py`, `tests/unit/test_dashboard_perguntas.py`

- [x] **D6 Placar da carteira**
  - Acceptance: cinco carteiras de cada aluno, com retorno, excesso sobre CDI, perda máxima e dias com preço carregado, com e sem taxa; resumo da turma: coleções em que o selado ganhou do CDI, em que a cesta ganhou do dólar, e a de menor perda máxima.
  - Verify: `uv run pytest tests/unit/test_dashboard_perguntas.py -k placar`
  - Files: `dashboard/perguntas.py`, `tests/unit/test_dashboard_perguntas.py`

- [x] **D7 Gráficos e interface**
  - Acceptance: `uv run streamlit run dashboard/app.py -- --origem ./dados_gold --carteira ./dados_carteira` abre sem erro; cada pergunta mostra o gráfico ou a mensagem de dados insuficientes; todo valor em reais traz data e unidade; a chave para dólar aparece nas perguntas em reais.
  - Verify: execução local e revisão visual
  - Files: `dashboard/graficos.py`, `dashboard/app.py`

- [x] **D8 Integração, ADR 007 e README**
  - Acceptance: testes de integração com a gold real passam; ADR 007 registra as escolhas (Streamlit nativo, cálculos fora da interface, leitura sem inferência de partição); README tem o comando do dashboard e a explicação das perguntas.
  - Verify: `uv run pytest -m integration tests/integration/test_dashboard_real.py`
  - Files: `tests/integration/test_dashboard_real.py`, `docs/adr-007-dashboard.md`, `README.md`

Ordem: D1 → D2 → D3 → D4 → D5 → D6 → D7 → D8
