# Plano técnico: módulo `silver`

Spec: `specs/SPEC-silver.md` (decisões em 2026-11-28)
Delta do coleta: `specs/SPEC-coleta-grupos.md`
Status: proposed

## Componentes

| Arquivo | Papel | Depende de |
|---|---|---|
| `coleta/tcgcsv.py` (+ `buscar_grupos`) | Busca `groups.json` no TCGCSV | http (já existe) |
| `coleta/keys.py`, `coleta/__main__.py` | Quinto objeto do dia: `groups.json` | tcgcsv |
| `silver/modelos.py` | Modelos Pydantic das cinco tabelas, com a regra de selado | — |
| `silver/transformar.py` | Converte cada raw em registros válidos ou quarentena | modelos |
| `silver/escrita.py` | Escreve Parquet com schemas pyarrow | modelos |
| `silver/leitura.py` | Lista e lê o raw (S3 ou pasta local) | config, storage |
| `silver/quarentena.py` | Grava rejeições com motivo | leitura |
| `silver/__main__.py` | CLI: reconstrução completa, `--origem`, `--destino`, log de contagens | todos |

## Ordem de implementação

Sequencial, porque cada passo usa o anterior.

1. **Delta do coleta (grupos):** fetch do `groups.json`, chave nova, testes existentes atualizados para cinco objetos.
2. **Scaffold da silver:** pacote `silver/`, dependências `pydantic` e `pyarrow` via `uv add`.
3. **Modelos:** cada tabela, com a regra de selado e a lista de exclusões. Testes com as amostras reais.
4. **Transformação:** cada fonte vira registros. Fonte com erro de formato vai para a quarentena.
5. **Escrita:** Parquet com schemas explícitos. Teste que lê de volta e confere tipos.
6. **Leitura e CLI:** `--origem` e `--destino` locais; depois o S3, com `moto` nos testes.
7. **Quarentena e log:** motivo por registro e contagem por tabela.
8. **Integração:** reconstrução a partir do `dados/` real e reexecução idêntica.
9. **Workflow:** passo `silver` no `coleta.yml`, depois da coleta.

## Riscos e mitigação

| Risco | Mitigação |
|---|---|
| Regra de selado deixa de fora um produto que deveria entrar | Lista explícita, com testes para cada item da amostra. Produto novo fora da lista vai para a quarentena com o motivo, e não entra em silencio. |
| `cdi_diario` com valores diferentes para o mesmo dia | Regra da primeira publicação, com divergência no log. Teste explícito. |
| Tipos do Parquet diferentes entre execuções | Schemas pyarrow fixos, com teste de leitura de volta. |
| Silver reconstruída com dados parciais de um dia | A silver lê todo o raw disponível. Um dia com falha de coleta só fica sem linhas, e não vira dado inventado. |
| `groups.json` maior que o esperado | Só o grupo 23237 vai para a silver `colecao`. O objeto no raw mantém a resposta original. |

## Checkpoints

- Após o passo 1: coleta grava cinco objetos e os testes do coleta passam.
- Após o passo 3: modelos aceitam as amostras reais e rejeitam tipos errados.
- Após o passo 5: Parquet lido de volta com os tipos do contrato.
- Após o passo 8: a reconstrução roda duas vezes com arquivos idênticos.
- Após o passo 9: o workflow roda a silver depois da coleta, sem alterar a coleta.

## Fora deste plano

- Gold, conversão para reais e dimensões.
- Histórico anterior à coleta.
- Reprocessamento incremental.

## Diagrama C4 (componentes)

```mermaid
C4Component
  Container_Boundary(silver, "silver") {
    Component(modelos, "modelos", "pydantic", "Registros tipados de cada tabela")
    Component(transformar, "transformar", "Python", "Converte o raw em registros e rejeita o que não confere")
    Component(quarentena, "quarentena", "Python", "Grava o que foi rejeitado com o motivo")
    Component(escrita, "escrita", "pyarrow", "Schemas fixos e Parquet determinístico")
    Component(main, "__main__", "CLI", "Reconstrói a silver inteira")
  }
  ContainerDb_Ext(raw, "raw/", "S3", "JSON bruto")
  ContainerDb_Ext(silver_s3, "silver/", "S3 Parquet", "Tabelas do contrato")
  Rel(main, transformar, "Usa")
  Rel(transformar, modelos, "Valida com")
  Rel(transformar, quarentena, "Envia rejeições")
  Rel(main, escrita, "Grava com")
  Rel(transformar, raw, "Lê")
  Rel(escrita, silver_s3, "Grava")
```
