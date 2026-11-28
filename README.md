# pokemon151

Projeto do módulo Data Collection and Storage (MBA Engenharia de Dados, Mackenzie).

## Coleção escolhida

- **Coleção:** SV: Scarlet & Violet 151
- **Sigla:** MEW
- **groupId (TCGplayer):** 23237
- **Lançamento:** 22/09/2023
- **Bucket RustFS:** `tcg`, prefixos `group_id=23237/`

A coleção é de 2023, fora da regra "lançada a partir de 2024". O aluno assume a exceção prevista para turmas com mais alunos que coleções na lista.

## Documentação SDD

- `specs/capability-map.md`: mapa de módulos e ordem de construção
- `specs/SPEC-*.md`: uma especificação por módulo (coleta, silver, gold, carteira, dashboard, observabilidade)
- `tasks/`: plano e tarefas de cada módulo
- `docs/adr-001` a `docs/adr-008`: decisões de arquitetura (o ADR 001 foi substituído pelo ADR 002)
- `docs/atam.md`: avaliação de arquitetura (ATAM), com cenários, riscos, pontos de sensibilidade e trade-offs
- `docs/rastreabilidade.md`: matriz requisito → objetivo → decisão → componente → evidência → estado

## Instalação

Requer Python 3.15 e [uv](https://docs.astral.sh/uv/).

```
uv sync
```

## Configuração

Copie `.env.example` para `.env` e preencha as credenciais da turma. O `.env` está no `.gitignore` e nunca deve ser versionado.

```
cp .env.example .env
```

O código não lê o `.env` sozinho. Antes de rodar localmente, exporte as variáveis na sessão do terminal:

- Bash: `set -a; source .env; set +a`
- PowerShell: `Get-Content .env | ForEach-Object { if ($_ -match '^([^=]+)=(.*)$') { [Environment]::SetEnvironmentVariable($matches[1], $matches[2], 'Process') } }`

Sem `DD_API_KEY`, a observabilidade fica desligada e o pipeline roda normalmente. Sem as `S3_*`, a coleta e as etapas que gravam no bucket param com erro de configuração.

## Comandos

```
uv run pytest                  # testes unitários, sem rede
uv run pytest -m integration   # fontes reais e servidor S3 em container: precisa de rede e do Docker em execução
uv run pytest --override-ini="addopts=" --cov=coleta --cov=silver --cov=gold --cov=carteira --cov=dashboard --cov=observabilidade --cov-report=term   # cobertura, com integração
uv run ruff check . && uv run ruff format --check .
uv run python -m coleta        # coleta do dia corrente (Brasília)
```

Testes de integração que gravam no bucket só rodam se `S3_BUCKET_TESTE` estiver definido, com um bucket separado do `tcg`.

## Modo local (`--destino`)

Para testar o coletor sem gravar no bucket da turma, grave em uma pasta local:

```
uv run python -m coleta --destino ./dados --data 2026-11-27
```

- Não precisa das variáveis `S3_*`.
- Grava o mesmo layout do bucket em `./dados/raw/...`. A pasta `dados/` está no `.gitignore`.
- Vale a mesma regra de não sobrescrever: rodar de novo não faz nenhuma requisição para as fontes.
- Use para testar o fluxo e desenvolver as camadas seguintes. Não use para preencher datas passadas, pela mesma razão do README: o TCGCSV só devolve o preço do momento.

Detalhes em `specs/SPEC-coleta-modo-local.md`.

## Silver

A silver é reconstruída a partir do `raw/` a cada execução, com as cinco tabelas do contrato da turma.

```
uv run python -m silver                                         # lê e grava no bucket tcg
uv run python -m silver --origem ./dados --destino ./dados_silver  # local, para testar
```

- Acessórios (Case, Binder, Poster) e Code Cards ficam fora da silver.
- Registros inválidos vão para `quarentena/silver/...`, com o motivo.
- O workflow roda a silver depois da coleta, mesmo se a coleta falhar.

Decisões e regras em `docs/adr-003-silver.md` e `specs/SPEC-silver.md`.

## Gold

A gold é o modelo dimensional (esquema estrela) lido pelo dashboard. Usa DuckDB sobre a silver de todas as coleções.

```
uv run python -m gold                                    # lê a silver do bucket e grava a gold
uv run python -m gold --origem ./dados_silver --destino ./dados_gold   # local, para testar
```

- Silver de colega com schema diferente do contrato é ignorada, e o arquivo aparece no log.
- A conversão para reais usa a cotação do próprio dia ou do dia útil anterior, nunca posterior.
- O workflow roda a gold depois da silver, mesmo se as anteriores falharem.

Decisões em `docs/adr-004-gold.md` e `specs/SPEC-gold.md`.

## Carteiras do desafio

Cinco carteiras, cada uma com R$ 1.000 no primeiro dia de coleta (27/11/2026), montadas só com dados desse dia:

- `selado`: 1 Booster Bundle
- `cesta_raras`: R$ 100 em cada uma das 10 cartas de maior preço, em unidades inteiras
- `PPP`: Psyduck, Poliwhirl e Pikachu em *Illustration Rare*, 1 unidade cada
- `dolar`: R$ 1.000 em dólar
- `cdi`: R$ 1.000 rendendo CDI

```
uv run python -m carteira                                          # lê a gold do bucket
uv run python -m carteira --origem ./dados_gold --destino ./dados_carteira   # local
```

- O valor de cada carteira é o de liquidação: vender tudo no dia, com taxa de venda de 15%. A saída também traz a linha sem taxa.
- O nome `PPP` foi escolhido pelo aluno. O contrato comum da turma usa `propria` para essa carteira, então quem filtrar por `propria` não a encontra.

Decisões em `specs/SPEC-carteira.md`, `docs/adr-005-carteiras.md` e `docs/adr-006-avaliacao-carteira.md`.

## Dashboard

Interface em Streamlit com as cinco perguntas do documento e o placar do desafio. Roda só na sua máquina.

```
uv run streamlit run dashboard/app.py -- --origem ./dados_gold --carteira ./dados_carteira
```

Sem os argumentos, o dashboard lê a gold e as carteiras do bucket, com as variáveis `S3_*`.

- Perguntas 1, 2 e 4 usam só a sua coleção. Perguntas 3 e 5 e o placar usam a turma.
- Com menos de dois dias de coleta, as perguntas de variação mostram a mensagem de dados insuficientes.
- Na pergunta 5 o risco é o desvio-padrão dos retornos diários em reais.
- As imagens das cartas aparecem numa coluna da tabela, com o link para o TCGplayer.

Decisões em `specs/SPEC-dashboard.md` e `docs/adr-007-dashboard.md`.

## Observabilidade com Datadog

Cada etapa do pipeline envia ao Datadog um evento de execução (resultado, duração, data de referência), os logs em JSON e métricas de dados (`colecao151.*`). Sem `DD_API_KEY`, nada é enviado e o pipeline roda igual.

Variáveis (secrets no GitHub e variáveis locais):

- `DD_API_KEY`: chave de API, usada pelo pipeline para enviar dados.
- `DD_SITE`: site da conta. Padrão `datadoghq.com` (US1).
- `DD_APP_KEY`: Application Key, só para criar o painel e os monitores (local).

Criar ou atualizar o painel e os monitores:

```
uv run python -m observabilidade.painel
```

O painel é um só, "Coleção 151: pipeline e dados", com filtro `env` no topo (padrão `prod`). Ele traz o status dos cinco monitores, as execuções de cada etapa, a duração, a coleta, a silver, a gold, a carteira e os logs de erro. Os monitores avaliam só `env:prod`.

Decisões em `specs/SPEC-observabilidade.md` e `docs/adr-008-observabilidade.md`.

## Agendamento no GitHub Actions

O workflow `.github/workflows/coleta.yml` roda `python -m coleta` todos os dias às 21h UTC, ou seja, 18h em Brasília, depois da atualização do TCGCSV (20h UTC).

Para configurar, em **Settings** → **Secrets and variables** → **Actions**, crie estes secrets:

- `S3_ENDPOINT`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`, `S3_REGION`, `S3_BUCKET`

Para rodar manualmente, use **Actions** → **coleta-diaria** → **Run workflow**.

- Acompanhe as execuções na aba **Actions**.
- O agendamento pode atrasar em horários de pico, e em repositórios públicos o GitHub desativa workflows agendados após 60 dias sem atividade. Faça um commit de vez em quando.

Detalhes e justificativa em `docs/adr-002-github-actions.md`. O ADR 001, do Railway, foi substituído.

## Lacunas na série

Um dia sem coleta fica como lacuna. Ela aparece no log do GitHub Actions e no Datadog como `resultado=falha`, e precisa ser explicada aqui. O monitor `Coleção 151: coleta sem dados do dia` avisa às 22h UTC quando a coleta das 21h não terminou com sucesso.

Não use `--data` com uma data passada para preencher lacunas. O TCGCSV devolve só os preços atuais, então gravar esses preços com a data de um dia passado seria dado inventado.

## Registro de lacunas

| Data | Motivo |
|---|---|
| 27/11/2026 | O raw do dia foi coletado na manhã de 28/11, a partir do snapshot que o TCGCSV publicou em 27/11 às 20h UTC (confirmado pelo cabeçalho `Last-Modified`). O preço é o de 27/11, mas a gravação foi no dia seguinte. As carteiras e o placar usam esse dia como primeiro dia. |
| 27/11/2026 (CDI) | A taxa CDI de 27/11 só foi publicada pelo Banco Central depois da coleta. A janela de 7 dias da coleta seguinte a inclui. Confira em `cdi_diario` se o dia apareceu. |
