# Spec: Carteira do colecionador (módulo `carteira`) — V1

Status: approved (2026-11-28)
Módulo: `carteira` (ver `specs/capability-map.md`)
Depende de: `gold` (implementado; roda na execução diária)
Coleção: SV: Scarlet & Violet 151, groupId 23237
Primeiro dia: 2026-11-27 (primeiro raw da coleção)

## Objective

Responder a pergunta do desafio: com R$ 1.000,00 no primeiro dia de coleta, o colecionador teria terminado o período com mais dinheiro em cartas, em selado, em dólar parado ou no CDI?

Cada uma das cinco carteiras começa com R$ 1.000,00, montada **somente com dados do primeiro dia**. Depois disso, a carteira é avaliada todos os dias pelo valor de liquidação: o que o colecionador receberia em reais se vendesse tudo naquele dia.

Sucesso: a tabela `gold_turma/carteira/group_id=23237/carteira.parquet` existe com uma linha por carteira por dia, e as quatro métricas do desafio podem ser calculadas a partir dela.

## Tech Stack

- Python 3.15, `uv`, `ruff`, `pytest`, `moto`
- DuckDB, como na gold (leitura da gold e da silver)
- `pyarrow` para o schema do contrato

Sem novas dependências.

## Commands

```
Test:         uv run pytest
Test (unit):  uv run pytest tests/unit
Test (int):   uv run pytest -m integration
Lint:         uv run ruff check . && uv run ruff format --check .
Carteira (S3):    uv run python -m carteira
Carteira (local): uv run python -m carteira --origem ./dados_gold --destino ./dados_carteira
```

## Project Structure

```
carteira/
  __main__.py     → CLI: reconstrução completa, --origem, --destino
  montagem.py     → composição de cada carteira no primeiro dia (só dados de D1)
  avaliacao.py    → valor de liquidação diário e caixa rendendo CDI
  metricas.py     → retorno acumulado, excesso sobre CDI, perda máxima, dias com preço carregado
  escrita.py      → gravação do contrato comum
tests/
  unit/           → regras de montagem, liquidação, CDI em dia útil, métricas
  integration/    → carteira a partir da gold real
```

## Carteiras

Todas começam com **R$ 1.000,00** no primeiro dia, convertidos pela PTAX de **venda** de 27/11/2026 (`cotacao_aplicada` = 5,543). Quem compra carta ou selado no TCGplayer compra dólar pela venda.

| Carteira | Regra de montagem (só dados de 27/11) |
|---|---|
| `selado` | Uma unidade do **Booster Bundle** (`151 Booster Bundle`, market US$ 160,95, cerca de R$ 892). Sobra em caixa. |
| `cesta_raras` | R$ 100,00 em cada uma das 10 cartas de maior `market_price` no primeiro dia, em unidades inteiras. Regra literal, mantida pelo aluno. |
| `PPP` | Uma unidade de cada uma das 3 cartas de *Illustration Rare*: **Psyduck (175/165)**, **Poliwhirl (176/165)** e **Pikachu (173/165)**. Total cerca de R$ 718,26. Sobra em caixa. |
| `dolar` | R$ 1.000,00 convertidos pela PTAX de venda e mantidos em dólar. |
| `cdi` | R$ 1.000,00 corrigidos pela taxa DI de cada dia útil, com juros compostos. |

**Regra do selado (aprovada na pergunta B, confirmada em 2026-11-28):** o selado de maior `market_price` com preço no primeiro dia cujo custo em unidades inteiras cabe nos R$ 1.000,00. Com os dados de 27/11, esse é o Booster Bundle, com 1 unidade.

**Carteira `PPP` (própria):** nome dado pelo aluno, para Psyduck, Poliwhirl e Pikachu. Regra definida pelo aluno e registrada em `docs/adr-005-carteiras.md`, com commit anterior ao primeiro cálculo da carteira.

**Cesta de raras:** a regra literal do documento foi mantida. Como as 10 cartas de maior preço custam centenas de reais cada, a expectativa é que quase todo o capital fique em caixa. Isso é um resultado da regra, e não um erro, e fica registrado no ADR.

## Avaliação diária

- **Cartas e selados:** valor do dia = unidades × `market_price` do dia × (1 − taxa de venda) × PTAX de compra do dia, mais o caixa.
- **Taxa de venda:** 15%, parâmetro do pipeline, com a hipótese declarada no ADR. O dashboard mostra o resultado com e sem a taxa.
- **Dólar:** valor do dia = dólares guardados × PTAX de compra do dia.
- **CDI:** valor do dia = capital × fator acumulado da taxa DI, com juros compostos, somente em dia útil. Sábado, domingo e feriado não rendem.
- **Caixa:** a sobra de cada carteira rende o CDI, como o capital da carteira `cdi`.
- **Preço ausente:** se um produto não tem preço no dia, usa o último preço observado, e o dia é marcado em `dias_com_preco_carregado`. Nada é gravado na silver nem na gold.

## Métricas

- **Retorno acumulado:** valor no último dia ÷ R$ 1.000,00 − 1.
- **Excesso sobre o CDI:** retorno acumulado da carteira − retorno acumulado da carteira `cdi`.
- **Perda máxima:** maior queda, em %, entre um pico do valor e o ponto mais baixo depois dele.
- **Dias com preço carregado:** número de dias em que algum item da carteira usou o último preço observado.

## Saída

Caminho: `gold_turma/carteira/group_id=23237/carteira.parquet`

| Coluna | Tipo |
|---|---|
| `data` | DATE |
| `group_id` | INTEGER |
| `carteira` | VARCHAR (`selado`, `cesta_raras`, `PPP`, `dolar`, `cdi`) |
| `valor_brl` | DOUBLE |
| `retorno_acumulado` | DOUBLE |
| `taxa_venda` | DOUBLE |

Colunas extras são permitidas. Reconstrução completa a cada execução, com arquivos idênticos entre execuções.

## Testing Strategy

- **Unitários:**
  - a composição usa só dados de 27/11: adicionar dias posteriores não muda a composição
  - a cesta pega as 10 de maior preço do primeiro dia
  - o selado escolhido é o de maior preço que cabe no orçamento
  - a carteira PPP compra exatamente as 3 IR escolhidas, 1 unidade cada
  - caixa não rende em sábado, domingo ou feriado
  - preço ausente usa o último observado e aparece em `dias_com_preco_carregado`
  - perda máxima com uma queda conhecida
- **Integração:** carteira a partir da gold real, com reexecução idêntica.

## Boundaries

- **Always:**
  - montar as carteiras só com dados do primeiro dia
  - manter a taxa de venda como parâmetro, e mostrar o resultado com e sem ela
  - marcar cada dia com preço carregado
- **Ask first:**
  - mudar qualquer regra de montagem depois do primeiro cálculo
  - mudar a taxa de venda
- **Never:**
  - escolher carta ou selado com preço de dia posterior ao primeiro
  - gravar preço inventado na silver ou na gold
  - alterar a regra de uma carteira depois de ver o resultado

## Success Criteria

1. `uv run python -m carteira --origem ./dados_gold --destino ./dados_carteira` gera uma linha por carteira por dia, com as colunas do contrato.
2. A composição de cada carteira não muda ao acrescentar dias posteriores.
3. A carteira `PPP` compra exatamente Psyduck, Poliwhirl e Pikachu IR, 1 unidade cada, com total de R$ 718,26 pela PTAX de 27/11.
4. A carteira `selado` compra 1 Booster Bundle.
5. A carteira `cdi` não rende em sábado, domingo ou feriado.
6. As quatro métricas são calculadas para as cinco carteiras.
7. Duas execuções seguidas geram arquivos idênticos.

## Out of Scope (Deferred)

- **Dashboard do placar:** pertence ao módulo `dashboard`.
- **Comparação entre alunos:** depende das carteiras de todos os colegas, e o placar fica no dashboard.
- **Outras regras de carteira:** a V1 usa as cinco regras acima.

## Decisões do aluno (2026-11-28)

1. **Selado:** Booster Bundle, 1 unidade, confirmado.
2. **Taxa de venda:** 15%, com resultado também sem a taxa.
3. **Nome da carteira própria:** `PPP`. O contrato comum usava o rótulo `propria`; o aluno escolheu `PPP`. Ver nota no ADR 005.

## Open Questions

Nenhuma.
