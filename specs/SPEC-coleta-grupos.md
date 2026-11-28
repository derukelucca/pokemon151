# Spec Delta: Coleta do endpoint de grupos (`groups.json`)

Status: proposed
Original: `specs/SPEC-coleta.md` (V1)
Motivo: a tabela silver `colecao` precisa de nome e data de lançamento da coleção, que não estão no raw atual.

## Objective

O coletor passa a gravar também a lista de coleções da categoria Pokémon, do TCGCSV, em cada execução diária. Assim, a silver `colecao` é derivada do raw, como as demais tabelas.

## Current Behavior

O `coleta` grava quatro objetos por dia (SPEC-coleta, Chaves de objeto): `products.json`, `prices.json`, `cotacao.json` e `cdi.json`.

## New Behavior

- Um quinto objeto por dia: `raw/tcgplayer/group_id=23237/data=AAAA-MM-DD/groups.json`.
- Conteúdo: a resposta original de `https://tcgcsv.com/tcgplayer/3/groups`, sem alteração.
- Mesma regra de idempotência: se a chave já existe, não consulta a fonte.
- Mesma regra de falha: se o endpoint falhar após as tentativas, a chave vira `falhou` e o código de saída é `1`.
- A chave tem o `group_id=23237` do caminho, mesmo que o objeto contenha todos os grupos da categoria. Isso mantém o layout de partição da turma.

## Success Criteria

1. Uma execução com sucesso grava os cinco objetos de `D`.
2. A segunda execução no mesmo dia não consulta nenhuma das fontes, incluindo o endpoint de grupos.
3. Uma falha só no endpoint de grupos não impede as outras quatro chaves, e o código de saída é `1`.
4. Os quatro objetos existentes continuam com o mesmo nome, formato e conteúdo.
5. O objeto `groups.json` contém o grupo `23237` com `name`, `abbreviation` e `publishedOn`.

## Boundaries

- Nada de existente muda: nomes, chaves dos outros quatro objetos e regras de horário.
- O `groups.json` é imutável, como o resto do `raw/`. Nunca é sobrescrito nem apagado.

## Open Questions

Nenhuma. Aprovado pelo aluno em 2026-11-28 como opção A da silver.
