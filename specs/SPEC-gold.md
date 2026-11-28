# Spec: Gold (módulo `gold`) — V1

Status: approved (2026-11-28)
Módulo: `gold` (ver `specs/capability-map.md`)
Depende de: `silver` (implementado; roda na execução diária)
Coleção: SV: Scarlet & Violet 151, groupId 23237

## Objective

Montar o modelo dimensional de preços que alimenta o dashboard: um esquema estrela no DuckDB, com Parquet no bucket por trás. O fato central é o preço diário de cada produto em cada acabamento, e cada pergunta do dashboard é uma agregação desse fato por alguma dimensão.

A gold é **derivada**: é reconstruída a cada execução a partir da silver, e pode ser sobrescrita. O aluno precisa dela para as cinco perguntas e para o desafio da carteira.

Sucesso: as tabelas da gold existem em `gold/group_id=23237/`, cada preço em reais pode ser refeito à mão a partir da cotação e da data registradas, e as cinco perguntas podem ser respondidas com uma consulta sobre o fato.

## Tech Stack

- Python 3.15, `uv`, `ruff`, `pytest`, `moto` (como nos módulos anteriores)
- DuckDB com a extensão `httpfs` para ler e gravar Parquet no S3 compatível
- `pyarrow` (já existe) para validar a saída

Nova dependência: `duckdb`. Ver Open Questions.

## Commands

```
Test:         uv run pytest
Test (unit):  uv run pytest tests/unit
Test (int):   uv run pytest -m integration
Lint:         uv run ruff check . && uv run ruff format --check .
Gold (S3):    uv run python -m gold
Gold local:   uv run python -m gold --origem ./dados_silver --destino ./dados_gold
```

Sem argumentos, a gold lê a silver de todas as coleções no bucket `tcg` e grava em `gold/group_id=23237/`. Com `--origem` e `--destino`, trabalha em pastas locais, como a silver.

## Project Structure

```
gold/
  __main__.py     → CLI: reconstrução completa, --origem, --destino
  consultas.py    → SQL do DuckDB de cada tabela da gold
  conexao.py      → conexão DuckDB com httpfs e credenciais S3 (ou pasta local)
  escrita.py      → gravação das tabelas em Parquet no caminho do contrato
tests/
  unit/           → SQL de cada tabela com dados sintéticos em pasta temporária
  integration/    → gold a partir da silver real
```

## Tabelas da gold

Caminho: `gold/group_id=23237/<tabela>.parquet`. O fato guarda os valores em reais e a cotação usada, para que qualquer valor possa ser refeito à mão.

| Tabela | Grão ou conteúdo |
|---|---|
| `fato_preco_diario` | um produto, em um acabamento, em um dia: preço de mercado (`market_price`), mínimo (`low_price`), médio (`mid_price`) e máximo (`high_price`) em dólar, mais os mesmos em reais, a cotação de compra aplicada e `data_ptax` (data do boletim usado) |
| `dim_produto` | `product_id`, nome, tipo (`carta` ou `selado`), categoria do selado, raridade, número, URL da imagem e URL da página no TCGplayer |
| `dim_colecao` | `group_id`, nome, sigla, série (`Scarlet & Violet` ou `Mega Evolution`), data de lançamento, responsável |
| `dim_data` | `data`, dia da semana, semana, mês |
| `dim_acabamento` | `acabamento` (`Normal`, `Holofoil`, `Reverse Holofoil` e os demais que a fonte trouxer) |
| `fato_cambio_diario` | um dia de calendário: a PTAX aplicada (compra e venda), `data_ptax` (data do boletim de origem) e o CDI do dia (zero em dia sem taxa) |

## Regras

**Fonte:** a gold lê a silver de **todas** as coleções, com o curinga `silver/preco_diario/*/*/*.parquet` e as tabelas de dimensão de todas as coleções. Assim, o dashboard de cada aluno enxerga a turma.

**Conversão para reais (ASOF JOIN):** o preço do dia D usa o boletim de fechamento da PTAX do próprio dia D, ou, se não existir, o do dia útil anterior mais próximo. Nunca se usa uma cotação posterior ao dia do preço.

```sql
SELECT p.data, p.product_id, p.acabamento, p.market_price,
       c.data AS data_ptax, c.cotacao_venda,
       p.market_price * c.cotacao_venda AS market_price_brl
FROM preco_diario p
ASOF JOIN cambio_diario c ON p.data >= c.data;
```

**Cotação usada na carteira:** o fato usa a cotação de venda, pois é o que o colecionador paga ao comprar. A carteira (módulo posterior) usa a cotação de compra para vender.

**Dias desde o lançamento:** não são guardados em nenhuma dimensão. São calculados na consulta, a partir de `dim_data` e da data de lançamento em `dim_colecao`.

**Série da coleção:** `Scarlet & Violet` quando o nome começa com `SV`, e `Mega Evolution` quando começa com `ME`. Nomes fora desses prefixos ficam como `Outra` e aparecem no log.

**Categoria do selado:** derivada do nome do produto (Booster Box, Elite Trainer Box, Booster Bundle, Mini Tin, Collection, Blister, Outro). Regra explícita, como a do selado na silver.

**Nulos:** `market_price` nulo continua nulo em reais. Nada é preenchido com zero, e a média e a variação ignoram nulos.

**Decomposição cambial:** `fato_preco_diario` guarda o suficiente para calcular, no dashboard, a variação em reais separada em efeito da carta, efeito do câmbio e efeito cruzado: `(1 + r_brl) = (1 + r_usd) × (1 + r_cambio)`. A gold não guarda a decomposição pronta, para que o cálculo fique auditável na consulta.

**Mapeamento dos campos de preço:** `low_price` vira mínimo, `mid_price` vira médio e `high_price` vira máximo, conforme o documento da disciplina.

## Reconstrução

- Cada execução lê a silver inteira e reescreve todas as tabelas da gold, como a silver faz com o raw.
- Por ser uma reconstrução completa, duas execuções seguidas geram arquivos idênticos.
- Os schemas são fixos: cada tabela tem os tipos definidos na consulta, e a gravação falha se o tipo mudar.

## Agendamento

- O workflow `.github/workflows/coleta.yml` ganha um passo `uv run python -m gold` depois do passo `silver`, com `if: always()`.

## Testing Strategy

- **Unitários** (`tests/unit/`, sem rede):
  - a junção ASOF escolhe o boletim do dia, e usa o dia útil anterior em fim de semana
  - a conversão para reais bate com a conta à mão de um caso da semana de 09/10 a 13/10
  - `market_price` nulo resulta em nulo em reais
  - a série e a categoria do selado seguem as regras de prefixo e de nome
  - a decomposição fecha: `(1 + r_brl) = (1 + r_usd) × (1 + r_cambio)` dentro de 1e-9
- **Integração** (`tests/integration/`, marcado `integration`): gold a partir da silver real em pasta local.
- Cobertura mínima de 80% em `gold/`.

## Boundaries

- **Always:**
  - usar só a cotação do próprio dia ou anterior
  - guardar a cotação usada e `data_ptax` junto de cada valor em reais
  - manter nulo como nulo
- **Ask first:**
  - mudar o grão de qualquer tabela
  - adicionar dependências além de `duckdb`
  - gravar a gold em outro caminho que não `gold/group_id=23237/`
- **Never:**
  - usar cotação posterior ao dia do preço
  - preencher preço ausente com zero ou com o último valor observado na gold (a carteira trata isso separadamente)
  - escrever gold no `raw/` ou na `silver/` de outra pessoa

## Success Criteria

1. `uv run python -m gold --origem ./dados_silver --destino ./dados_gold` gera as seis tabelas com os tipos definidos.
2. Duas execuções seguidas geram arquivos idênticos.
3. Para um preço de 09/10 a 13/10, o valor em reais usa a PTAX de 09/10 e `data_ptax` registra 2026-10-09.
4. Um `market_price` nulo aparece nulo em `market_price_brl`.
5. `dim_colecao` tem `serie = Scarlet & Violet` para a 151, e `dim_produto` tem a categoria do selado preenchida para todo selado.
6. A decomposição cambial fecha dentro de 1e-9 para todos os produtos com preço nos dois dias.
7. A gold lê a silver de todas as coleções, e aparece no log quantas coleções entraram.

## Out of Scope (Deferred)

- **Carteira do desafio:** módulo `carteira`, depois da gold.
- **Perguntas do dashboard:** o dashboard lê a gold, e não é parte deste módulo.
- **Dias desde o lançamento como coluna:** calculado na consulta, por decisão do documento.
- **Histórico anterior à coleta:** é o "ir além".

## Decisões do aluno (2026-11-28)

1. **Dependência `duckdb` com `httpfs`:** aprovado.
2. **Silver dos colegas com schema diferente:** a gold **pula** o arquivo, não o módulo inteiro. Cada arquivo lido de outra coleção é comparado com o schema esperado. Se não bater, o arquivo fica de fora da gold e o nome dele aparece no log. (Interpretação do "sim" à pergunta 2; se o aluno quis dizer "aceito o risco", isso muda.)
3. **Categoria do selado:** lista aprovada como está.
4. **Execução:** a gold roda no `coleta.yml`, depois da silver, com `if: always()`.

## Open Questions

Nenhuma.
