# Spec Delta: Modo local do coletor (`--destino`)

Status: implemented
Original: `specs/SPEC-coleta.md` (V1, aprovada em 2026-11-28)
Módulo: `coleta`

## Objective

Permitir rodar o coletor inteiro na máquina do aluno, gravando em uma pasta local com o mesmo layout de chaves do bucket, sem tocar no `tcg` da turma e sem depender das credenciais S3. Serve para testar o fluxo antes de agendar, e para desenvolver silver e gold sobre dados reais sem gravar nada na série compartilhada.

## Current Behavior

Toda gravação vai para o bucket `tcg` via S3. O comando exige as cinco variáveis `S3_*` (ver SPEC-coleta, Comportamento, e a saída 2 em caso de ausência).

## New Behavior

- Novo parâmetro opcional: `--destino CAMINHO`.
- Com `--destino`, o coletor grava em `CAMINHO/raw/<fonte>/group_id=23237/data=AAAA-MM-DD/<arquivo>`, com o mesmo layout de chave da spec original.
- Com `--destino`, as variáveis `S3_*` não são lidas nem exigidas.
- A regra de idempotência vale também localmente: se o arquivo existe, retorna `ja_existe` e não consulta a fonte. Nenhum arquivo é sobrescrito ou apagado.
- Os códigos de saída e o log continuam iguais: `0`, `1` se alguma fonte falhou, e os status `gravado`, `ja_existe`, `falhou`.
- Sem `--destino`, o comportamento atual não muda.

## Success Criteria

1. `uv run python -m coleta --destino ./dados --data 2026-11-27` cria as quatro chaves em `./dados/raw/...`, com o corpo original de cada fonte.
2. Duas execuções no mesmo `--destino` e na mesma data deixam os mesmos arquivos, e a segunda não faz nenhuma requisição de rede para as fontes.
3. Com `--destino`, o comando roda sem nenhuma variável `S3_*` definida.
4. Sem `--destino`, o comando continua exigindo as variáveis `S3_*` e saindo com código 2 se faltarem.
5. Falha em uma fonte não impede as outras, e o código de saída é `1`.
6. Os testes unitários do modo local não usam o S3 nem a rede (fontes simuladas com `respx`, arquivos em pasta temporária).
7. A pasta `dados/` fica no `.gitignore`, e nenhum arquivo dela é versionado.
8. O workflow do GitHub Actions continua usando S3 e não passa `--destino`.

## Boundaries

- Always: manter a regra de nunca sobrescrever, também no modo local. Usar pasta temporária nos testes.
- Ask first: qualquer outro parâmetro novo, ou mudança no layout das chaves.
- Never: usar o modo local para preencher datas passadas com preços atuais. A regra do README vale aqui também, porque o TCGCSV só devolve o preço do momento.
- Never: gravar o modo local dentro de `raw/` do bucket, nem usar o bucket `tcg` nos testes.

## Open Questions

1. O default de `--destino`, quando passado sem valor, deve ser `./dados`? Proposta: não há default, o parâmetro é obrigatório quando usado.
2. Aprovar esta spec para o plano e as tarefas do modo local, com a numeração T11 a T13 em `tasks/todo.md`?
