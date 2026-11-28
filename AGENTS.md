# AGENTS.md

Instruções para agentes de código neste repositório.

## Projeto

Pipeline diário da coleção SV: Scarlet & Violet 151 (groupId 23237). Módulos: `coleta` (raw), `silver` (contrato e quarentena), `gold` (DuckDB, ASOF JOIN), `carteira` (desafio das carteiras), `dashboard` (Streamlit local), `observabilidade` (Datadog por API HTTP).

Leia antes de mudar algo:
- `docs/00_persona.md` e `docs/01_objetivos_negocio.md`: para quem é e por quê.
- `specs/capability-map.md` e a spec do módulo em `specs/SPEC-*.md`.
- `docs/adr-*.md`: decisões já tomadas. Não contrarie um ADR sem escrever outro.
- `docs/rastreabilidade.md`: requisito → componente → evidência.

## Como trabalhar

- SDD: spec, plano e tarefas aprovados antes de implementar. Depois, executar sem pedir confirmação entre tarefas.
- Pausar antes de: `git push`, escrita no bucket `tcg` compartilhado, nova dependência não aprovada.
- Nunca gravar o preço do dia anterior com a data de hoje. A coleta de hoje só depois das 20h UTC.
- Silver e gold aceitam colunas extras do contrato. Acessórios e Code Cards ficam fora da silver.
- Português (Brasil) em documentação, mensagens e comentários.

## Comandos

```
python -m uv sync
python -m uv run pytest                  # unitários, sem rede
python -m uv run pytest -m integration   # fontes reais
python -m uv run ruff format . && python -m uv run ruff check .
python -m uv run python -m observabilidade.painel   # painel e monitores no Datadog
```

`uv` pode não estar no PATH do bash no Windows: use `python -m uv`.

## Segredos

- Credenciais do bucket e do Datadog ficam em variáveis de ambiente ou em secrets do GitHub.
- Nunca escreva chave em arquivo versionado. Um teste de fixture remove `DD_API_KEY` e `DD_APP_KEY` do ambiente.
- `.env` e `.coverage` estão no `.gitignore`.

## Commits

Formato de tarefa: `tipo(T-xx): descrição [RF-yy]`, a partir do próximo commit. O histórico anterior não é reescrito.

## Dados locais

`dados/`, `dados_silver/`, `dados_gold/` e `dados_carteira/` são saídas locais, ignoradas pelo git. Não versionar nem apagar sem perguntar.
