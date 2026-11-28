# Tarefas: módulo `observabilidade`

Spec: `specs/SPEC-observabilidade.md` · Plano: `tasks/plan-observabilidade.md`

- [x] **O1 Config e desligamento**
  - Acceptance: sem `DD_API_KEY`, `config` retorna desligado e nenhum envio é feito; com a chave, lê `DD_SITE` (padrão `datadoghq.com`).
  - Verify: `uv run pytest tests/unit/test_observabilidade_config.py`
  - Files: `observabilidade/__init__.py`, `observabilidade/config.py`, `tests/unit/test_observabilidade_config.py`

- [x] **O2 Envio com falha isolada**
  - Acceptance: envia logs e métricas por HTTP com `urllib`; timeout curto; 3 tentativas; erro vira aviso no log sem exceção para o pipeline.
  - Verify: `uv run pytest tests/unit/test_observabilidade_envio.py`
  - Files: `observabilidade/envio.py`, `tests/unit/test_observabilidade_envio.py`

- [x] **O3 Logs JSON**
  - Acceptance: formatter emite JSON com `service`, `etapa`, `execucao_id`, nível e mensagem; ligado em `coleta`, `silver`, `gold` e `carteira`.
  - Verify: `uv run pytest tests/unit/test_observabilidade_logs.py`
  - Files: `observabilidade/logs.py`, `tests/unit/test_observabilidade_logs.py`

- [x] **O4 Evento de execução**
  - Acceptance: cada etapa envia `status` (`ok` ou `falha`), `etapa`, `duracao_s` e `data_referencia`, inclusive quando levanta exceção.
  - Verify: `uv run pytest tests/unit/test_observabilidade_execucao.py`
  - Files: `observabilidade/execucao.py`, `tests/unit/test_observabilidade_execucao.py`

- [x] **O5 Métricas de dados**
  - Acceptance: métricas `colecao151.*` com tags `etapa` e `group_id`, usando a data de referência da etapa; cobre produtos, preços, quarentena, dias carregados, PTAX e CDI.
  - Verify: `uv run pytest tests/unit/test_observabilidade_execucao.py -k metricas`
  - Files: `observabilidade/execucao.py`, `tests/unit/test_observabilidade_execucao.py`

- [x] **O6 Integração no pipeline e workflow**
  - Acceptance: `coleta`, `silver`, `gold` e `carteira` usam a observabilidade; falha de envio não altera o código de saída; `coleta.yml` passa `DD_API_KEY` e `DD_SITE` dos secrets, com `if: always()`.
  - Verify: testes existentes passam; execução manual do workflow gera eventos das quatro etapas.
  - Files: `coleta/__main__.py`, `silver/__main__.py`, `gold/__main__.py`, `carteira/__main__.py`, `.github/workflows/coleta.yml`

- [x] **O7 Painel e monitores por API**
  - Acceptance: script cria ou atualiza dashboard e monitores a partir de `observabilidade/definicoes/`; verifica permissão de escrita antes; monitores: etapa com falha, coleta sem dados às 22h UTC, quarentena acima de zero, PTAX ou CDI ausentes.
  - Verify: execução do script contra o Datadog; monitor de falha dispara com teste forçado.
  - Files: `observabilidade/painel.py`, `observabilidade/definicoes/*.json`

- [ ] **O8 ADR, README e cobertura**
  - Acceptance: ADR 008 registra envio por HTTP e desligamento sem chave; README explica as variáveis `DD_API_KEY` e `DD_SITE` e o script de painel; cobertura do módulo ≥ 80%.
  - Verify: `uv run pytest --cov=observabilidade`
  - Files: `docs/adr-008-observabilidade.md`, `README.md`

Ordem: O1 → O2 → O3 → O4 → O5 → O6 → O7 → O8
