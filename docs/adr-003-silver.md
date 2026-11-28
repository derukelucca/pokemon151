# ADR 003: Silver a partir do raw, com reconstrução completa

Status: accepted (2026-11-28)

## Contexto

A silver é o contrato comum da turma: o dashboard de cada aluno lê a silver dos colegas. Precisa de nomes e tipos fixos, nulos preservados e registros inválidos isolados com motivo. Também precisa poder ser reconstruída a partir do `raw/`, que é imutável.

## Decisões

1. **Reconstrução completa a cada execução.** Cada run lê todo o `raw/` e reescreve as cinco tabelas. Não há estado entre execuções, então duas execuções seguidas geram arquivos idênticos. O volume da coleção (cerca de 250 produtos e 400 preços por dia) torna isso barato.
2. **Silver e quarentena são derivadas.** Podem ser sobrescritas. O `raw/` continua imutável.
3. **Schemas pyarrow fixos.** Cada tabela tem um schema explícito. Os tipos do contrato não mudam entre execuções.
4. **Classificação de produto por lista explícita.**
   - Carta: tem `Number` em `extendedData`.
   - Selado: nome contém um dos tipos de inclusão (Booster Pack, Booster Bundle, Elite Trainer Box, Mini Tin, Ultra-Premium Collection, Premium Collection, ex Collection, Costco, Sam's Club).
   - Excluído: nome contém `Case`, `Binder`, `Poster` ou `Code Card`. Acessórios não entram na silver, por decisão do aluno.
   - Sem classificação: vai para a quarentena com o motivo, em vez de entrar em silêncio.
5. **Preços só de produtos da silver.** O `prices.json` traz preços de acessórios. Eles são removidos de `preco_diario`, para que nenhum preço aponte para um produto que não está na `produto`.
6. **Boletim PTAX pelo valor real.** Só `Fechamento PTAX` entra no câmbio. Esse é o valor devolvido pela API, e não o `Fechamento` do documento da disciplina.
7. **CDI pela primeira publicação.** Cada dia usa o valor do primeiro raw em que apareceu. Divergências são registradas no log, sem trocar o valor.
8. **Quarentena com motivo.** Cada rejeição guarda tabela, chave do raw, campo, valor e motivo, em `quarentena/silver/<tabela>/group_id=23237/data=AAAA-MM-DD/registros.json`.
9. **Silver roda mesmo se a coleta falhar.** O passo do workflow tem `if: always()`. Assim, uma falha da coleta não impede a silver de refletir os dias anteriores.

## Consequências

- Quarentena e silver de um dia podem ficar com arquivos antigos quando o raw muda. Como a conta de serviço não pode apagar objetos, arquivos de quarentena que deixaram de existir permanecem no bucket. Isso precisa ser lido com a data do registro de quarentena em mente.
- A reconstrução relê o raw inteiro. Se o volume crescer muito, será preciso reprocessar de forma incremental. Não é esperado com a coleção.

## Alternativas consideradas

- **Processamento incremental por dia:** mais complexo, e não ganha nada com este volume.
- **Manter preços de acessórios em `preco_diario`:** contradiz a decisão de excluí-los da silver.
- **Usar `Fechamento` como no documento:** descartado, porque a API devolve `Fechamento PTAX`.
