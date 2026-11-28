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
- `specs/SPEC-coleta.md`: especificação do módulo de coleta
- `docs/adr-001-railway-cron.md`: decisão sobre o agendamento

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

Para rodar localmente, exporte as variáveis antes do comando, porque o projeto ainda não lê o `.env` sozinho.

## Comandos

```
uv run pytest                  # testes unitários, sem rede
uv run pytest -m integration   # fontes reais, precisa de rede
uv run ruff check . && uv run ruff format --check .
uv run python -m coleta        # coleta do dia corrente (Brasília)
```

Testes de integração que gravam no bucket só rodam se `S3_BUCKET_TESTE` estiver definido, com um bucket separado do `tcg`.

## Agendamento no Railway

O serviço `coleta` roda `python -m coleta` com o cron `0 21 * * *` (UTC), ou seja, 18h em Brasília, depois da atualização do TCGCSV (20h UTC).

- As variáveis `S3_*` ficam em *Variables* do serviço.
- Acompanhe as execuções em *Cron Runs* ou com `railway cron list`.
- Uma execução que ainda estiver ativa no horário seguinte é pulada pelo Railway. O processo termina sozinho ao final da coleta.

Detalhes e justificativa em `docs/adr-001-railway-cron.md`.

## Lacunas na série

Um dia sem coleta fica como lacuna. Ela aparece no log do Railway como `falhou` e precisa ser explicada aqui.

Não use `--data` com uma data passada para preencher lacunas. O TCGCSV devolve só os preços atuais, então gravar esses preços com a data de um dia passado seria dado inventado.

## Registro de lacunas

| Data | Motivo |
|---|---|
| — | — |
