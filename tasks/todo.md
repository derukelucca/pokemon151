# Tarefas: módulo `coleta`

Spec: `specs/SPEC-coleta.md` · Plano: `tasks/plan.md`

- [x] **T1 Scaffold do projeto**
  - Acceptance: `uv sync` funciona; pytest e ruff rodam sem erro; a pasta `coleta/` existe com `__init__.py`; `.env.example` lista as cinco variáveis `S3_*` sem valores reais; marcador `integration` registrado no pytest.
  - Verify: `uv run pytest` (0 testes, sem erro) e `uv run ruff check .`
  - Files: `pyproject.toml`, `.env.example`, `coleta/__init__.py`, `tests/unit/__init__.py`, `tests/integration/__init__.py`

- [x] **T2 Config e chaves de objeto**
  - Acceptance: `chave_raw(fonte, data, arquivo)` gera exatamente os quatro formatos da spec; `GROUP_ID == 23237`; data padrão é a de hoje em `America/Sao_Paulo`; variável S3 ausente gera erro claro.
  - Verify: `uv run pytest tests/unit/test_keys.py tests/unit/test_config.py`
  - Files: `coleta/config.py`, `coleta/keys.py`, `tests/unit/test_keys.py`, `tests/unit/test_config.py`

- [x] **T3 Storage sem sobrescrita**
  - Acceptance: `existe(chave)` retorna verdadeiro para objeto existente; `gravar_se_ausente` não grava se a chave já existe e retorna `ja_existe`; grava corpo idêntico ao recebido e retorna `gravado`; nunca chama delete.
  - Verify: `uv run pytest tests/unit/test_storage.py` (com `moto`)
  - Files: `coleta/storage.py`, `tests/unit/test_storage.py`

- [x] **T4 Cliente HTTP compartilhado**
  - Acceptance: toda requisição envia o User-Agent informado; há pausa de pelo menos 100 ms entre chamadas ao TCGCSV; 5xx é tentado até 3 vezes com espera crescente; 4xx não é tentado de novo.
  - Verify: `uv run pytest tests/unit/test_http.py` (com `respx`)
  - Files: `coleta/http.py`, `tests/unit/test_http.py`

- [x] **T5 Fonte TCGCSV**
  - Acceptance: busca `products` e `prices` de `https://tcgcsv.com/tcgplayer/3/23237/...`; devolve o corpo original sem transformação; levanta erro claro em falha após as tentativas.
  - Verify: `uv run pytest tests/unit/test_tcgcsv.py`; uma chamada manual salva amostra em `tests/fixtures/tcgcsv_products.json`
  - Files: `coleta/tcgcsv.py`, `tests/unit/test_tcgcsv.py`, `tests/fixtures/tcgcsv_products.json`

- [x] **T6 Fontes do Banco Central**
  - Acceptance: PTAX usa `MM-DD-AAAA` na URL e grava todos os boletins; em dia sem boletim, grava a lista vazia; CDI usa janela `DD/MM/AAAA` de D-7 a D; corpo original gravado.
  - Verify: `uv run pytest tests/unit/test_bcb.py`; amostras de um dia útil e de um sábado salvas em `tests/fixtures/`
  - Files: `coleta/bcb.py`, `tests/unit/test_bcb.py`, `tests/fixtures/ptax_*.json`, `tests/fixtures/cdi_*.json`

- [x] **T7 Orquestração e CLI**
  - Acceptance: para cada uma das quatro chaves registra `gravado`, `ja_existe` ou `falhou`; uma falha não impede as outras; código de saída diferente de zero se houver `falhou`; `--data` aceita `AAAA-MM-DD`; log inclui hora UTC da execução.
  - Verify: `uv run pytest tests/unit/test_main.py`
  - Files: `coleta/__main__.py`, `tests/unit/test_main.py`

- [x] **T8 Testes de integração**
  - Acceptance: coleta real de um dia útil grava as quatro chaves em bucket de teste; segunda execução no mesmo dia retorna `ja_existe` para todas; testes marcados como `integration`.
  - Verify: `uv run pytest -m integration`
  - Files: `tests/integration/test_coleta_real.py`, `tests/integration/conftest.py`

- [x] **T9 ADR e configuração de agendamento**
  - Acceptance: `docs/adr-001-railway-cron.md` registra a escolha de cron de serviço do Railway, o horário de 21h UTC e as alternativas consideradas; README traz o comando de execução e a regra de horário.
  - Verify: revisão do ADR e do README
  - Files: `docs/adr-001-railway-cron.md`, `README.md`

- [ ] **T10 Coleta de hoje (28/11/2026)**
  - Acceptance: depois das 20h UTC, executar `uv run python -m coleta --data 2026-11-28`; as quatro chaves de `group_id=23237/data=2026-11-28/` existem no bucket `tcg`; o README registra a hora da execução.
  - Verify: listagem do prefixo no bucket e log da execução
  - Files: `README.md`

Ordem: T1 → T2 → T3 → T4 → T5 → T6 → T7 → T8 → T9 → T10

## Delta: modo local (`specs/SPEC-coleta-modo-local.md`)

- [x] **T11 Armazenamento local sem sobrescrita**
  - Acceptance: `existe_local(raiz, chave)` e `gravar_local_se_ausente(raiz, chave, corpo)` gravam em `raiz/<chave>`, criando as pastas; nunca sobrescrevem; retornam `gravado` ou `ja_existe`; não deixam arquivo temporário após a gravação.
  - Verify: `uv run pytest tests/unit/test_local.py`
  - Files: `coleta/local.py`, `tests/unit/test_local.py`

- [x] **T12 Parâmetro `--destino` na CLI**
  - Acceptance: com `--destino`, o coletor não lê nem exige `S3_*`; sem `--destino`, o comportamento de antes não muda (inclusive código 2 sem variáveis).
  - Verify: `uv run pytest tests/unit/test_main.py`
  - Files: `coleta/__main__.py`, `tests/unit/test_main.py`

- [x] **T13 Documentação e proteção do modo local**
  - Acceptance: `dados/` está no `.gitignore`; README tem a seção de modo local com o comando e a regra de datas passadas.
  - Verify: `git check-ignore dados/raw` retorna o caminho
  - Files: `.gitignore`, `README.md`
