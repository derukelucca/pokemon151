# Plano técnico: módulo `carteira`

Spec: `specs/SPEC-carteira.md` (approved 2026-11-28)
ADR: `docs/adr-005-carteiras.md` (commit `7ef4996`, antes de qualquer cálculo)
Status: proposed

## Componentes

| Arquivo | Papel | Depende de |
|---|---|---|
| `carteira/montagem.py` | Monta as cinco carteiras no primeiro dia (27/11), só com dados de D1 | gold |
| `carteira/avaliacao.py` | Valor de liquidação diário, caixa e dólar, CDI em dia útil | montagem |
| `carteira/metricas.py` | Retorno acumulado, excesso sobre CDI, perda máxima, dias com preço carregado | avaliacao |
| `carteira/escrita.py` | Parquet no contrato `gold_turma/carteira/group_id=23237/` | metricas |
| `carteira/__main__.py` | CLI `--origem`, `--destino`, S3 por padrão, log de métricas | todos |

## Ordem de implementação

1. **Scaffold:** pacote `carteira/`, sem dependência nova.
2. **Montagem:** as cinco regras em D1. A carteira `PPP` compra Psyduck, Poliwhirl e Pikachu IR. `selado` compra 1 Booster Bundle. `cesta_raras` pega as 10 maiores de D1. `dolar` e `cdi` começam com R$ 1.000.
3. **Avaliação:** valor diário pela liquidação, com taxa de venda de 15% e caixa rendendo CDI em dia útil.
4. **Métricas:** as quatro do desafio, com e sem a taxa.
5. **Escrita e CLI:** schema fixo, local e S3.
6. **Integração:** carteira a partir da gold real, reexecução idêntica.
7. **Workflow, ADR e README:** passo `carteira` no `coleta.yml`, depois da gold.
8. **Carteira de hoje:** verificação no bucket, pendente junto com S9 e G9.

## Riscos e mitigação

| Risco | Mitigação |
|---|---|
| Composição mudar ao entrar dia novo | Teste explícito: acrescentar dias posteriores não altera a montagem. |
| Cesta com R$ 100 por carta quase toda em caixa | Comportamento da regra, registrado no ADR 005. Teste verifica que a regra é aplicada, e não que a cesta compre algo. |
| Nome `PPP` não bater com o contrato comum | Aviso no ADR 005. Decisão do aluno. |
| Preço ausente em um dia | Último preço observado, com marcação em `dias_com_preco_carregado`. |
| CDI em fim de semana | Caixa não rende, com teste de sábado e domingo. |
| Dólar em aberto no último dia | Avaliado pela PTAX de compra do dia. |

## Checkpoints

- Após o passo 2: as cinco composições conferem com as contas à mão de D1.
- Após o passo 4: métricas conferem com um caso sintético de queda conhecida.
- Após o passo 6: carteira reconstruída duas vezes gera arquivos idênticos.
- Após o passo 7: o workflow roda carteira depois da gold, sem alterar o que já funciona.

## Fora deste plano

- Dashboard do placar (módulo `dashboard`).
- Comparação com a carteira de outros alunos.

## Diagrama C4 (componentes)

```mermaid
C4Component
  Container_Boundary(carteira, "carteira") {
    Component(entrada, "entrada", "DuckDB", "Lê a gold: preços, câmbio e CDI")
    Component(montagem, "montagem", "Python", "Compõe as cinco carteiras no primeiro dia")
    Component(avaliacao, "avaliacao", "Python", "Avalia cada dia com o câmbio e o CDI do dia")
    Component(metricas, "metricas", "Python", "Retorno, perda máxima e comparações")
    Component(calculo, "calculo", "Python", "Orquestra montagem, avaliação e métricas")
    Component(escrita, "escrita", "pyarrow", "Grava a carteira em Parquet")
    Component(main, "__main__", "CLI", "Executa o cálculo e grava o resultado")
  }
  ContainerDb_Ext(gold_s3, "gold/", "S3 Parquet", "Entrada")
  ContainerDb_Ext(carteira_s3, "carteira/", "S3 Parquet", "Saída")
  Rel(main, calculo, "Usa")
  Rel(calculo, entrada, "Lê com")
  Rel(calculo, montagem, "Monta com")
  Rel(calculo, avaliacao, "Avalia com")
  Rel(calculo, metricas, "Calcula com")
  Rel(main, escrita, "Serializa com")
  Rel(entrada, gold_s3, "Lê")
  Rel(escrita, carteira_s3, "Grava")
```
