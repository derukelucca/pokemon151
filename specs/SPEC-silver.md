# Spec: Silver (módulo `silver`) — V1

Status: proposed
Módulo: `silver` (ver `specs/capability-map.md`)
Depende de: `coleta` (approved, implementado)
Coleção: SV: Scarlet & Violet 151, groupId 23237

## Objective

Transformar o `raw/` da coleção em tabelas Parquet tipadas e validadas, no contrato comum da turma. O dashboard de cada aluno lê a silver dos colegas, então nomes e tipos das colunas mínimas são fixos.

A silver é **derivada**: é reconstruída a partir do `raw/` a cada execução. Por isso pode ser sobrescrita. O `raw/` continua imutável.

Sucesso: depois de cada coleta diária, as cinco tabelas da silver refletem todo o `raw/` disponível, com tipos exatos, nulos preservados e registros inválidos isolados em quarentena com o motivo.

## Tech Stack

- Python 3.15, `uv`, `ruff`, `pytest`, `respx`, `moto` (como no `coleta`)
- Validação: `pydantic` (exigido pelo documento da disciplina)
- Escrita Parquet: `pyarrow` (schemas explícitos, para garantir os tipos do contrato)
- Leitura do S3: `boto3`, mesmo cliente do `coleta`

Novas dependências: `pydantic` e `pyarrow`. Ver Boundaries.

## Commands

```
Test:         uv run pytest
Test (unit):  uv run pytest tests/unit
Lint:         uv run ruff check . && uv run ruff format --check .
Silver (S3):  uv run python -m silver
Silver local: uv run python -m silver --origem ./dados --destino ./dados_silver
```

Sem argumentos, o comando lê todo o `raw/` do bucket `tcg` e reconstrói as cinco tabelas silver da coleção 23237. `--origem` e `--destino` trocam o S3 por uma pasta local, com o mesmo layout, como no `coleta --destino`.

## Project Structure

```
silver/
  __main__.py     → CLI: reconstrução completa, --origem, --destino
  leitura.py      → lista e lê o raw/ (S3 ou pasta local)
  modelos.py      → modelos Pydantic de cada tabela
  transformar.py  → raw JSON → registros validados ou quarentena
  escrita.py      → gravação Parquet com schema pyarrow
  quarentena.py   → registros rejeitados com motivo
tests/
  unit/           → modelos, transformações e escrita com fixtures do raw
  integration/    → reconstrução a partir do raw real da coleta
```

## Contrato das tabelas silver

Caminhos no bucket (ou na pasta de destino). Colunas mínimas, nomes e tipos fixos; colunas extras são permitidas.

| Tabela | Caminho | Grão | Colunas mínimas |
|---|---|---|---|
| `colecao` | `silver/colecao/group_id=23237/colecao.parquet` | uma coleção | `group_id` INTEGER, `nome` VARCHAR, `sigla` VARCHAR, `data_lancamento` DATE, `responsavel` VARCHAR |
| `produto` | `silver/produto/group_id=23237/produto.parquet` | um produto | `product_id` INTEGER, `group_id` INTEGER, `nome` VARCHAR, `tipo_produto` VARCHAR, `raridade` VARCHAR, `numero` VARCHAR, `image_url` VARCHAR, `url` VARCHAR |
| `preco_diario` | `silver/preco_diario/group_id=23237/data=AAAA-MM-DD/preco.parquet` | um produto, um acabamento, um dia | `data` DATE, `product_id` INTEGER, `group_id` INTEGER, `acabamento` VARCHAR, `market_price` DOUBLE, `low_price` DOUBLE, `mid_price` DOUBLE, `high_price` DOUBLE, `moeda` VARCHAR, `fonte` VARCHAR, `chave_raw` VARCHAR |
| `cambio_diario` | `silver/cambio_diario/group_id=23237/cambio.parquet` | um dia útil com PTAX | `data` DATE, `cotacao_compra` DOUBLE, `cotacao_venda` DOUBLE, `data_hora_cotacao` TIMESTAMP, `boletim` VARCHAR, `chave_raw` VARCHAR |
| `cdi_diario` | `silver/cdi_diario/group_id=23237/cdi.parquet` | um dia útil com taxa | `data` DATE, `taxa_dia` DOUBLE, `chave_raw` VARCHAR |

Valores fixos:
- `moeda` = `USD`
- `fonte` = `tcgplayer`
- `boletim` = `Fechamento PTAX` (valor real da API, ver SPEC-coleta, Achados)
- `taxa_dia` em % ao dia, como publicada

## Regras de transformação

**`colecao`:** uma linha, com dados da coleção. `data_lancamento` vem de `publishedOn` (2023-09-22). `sigla` vem de `abbreviation` (MEW). `nome` vem de `name`. `responsavel` vem da configuração (ver Open Questions).

**`produto`:** uma linha por `productId` com a versão mais recente do `products.json` disponível no raw.
- `nome` = `name`; `image_url` = `imageUrl`; `url` = `url`.
- `raridade` = `extendedData` com `name = "Rarity"`; `numero` = `extendedData` com `name = "Number"`.
- `tipo_produto` = `carta` quando o produto tem `Number` em `extendedData`.
- Produtos sem `Number` são `selado` apenas se o nome casar com um tipo de produto selado (regra abaixo). Os demais **não entram na silver**. Acessórios e Code Cards ficam fora da tabela, por decisão do aluno.

Regra de selado (proposta, pendente de confirmação):
- **Inclui** (selado): `Booster Pack`, `Booster Bundle`, `Elite Trainer Box`, `Mini Tin`, `Ultra-Premium Collection`, `Premium Collection`, `: ... ex Collection`, e bundles de varejo (`Costco`, `Sam's Club`).
- **Exclui** (não entra na silver): qualquer nome com `Case`, `Binder`, `Poster`, e `Code Card` (digital).
- Qualquer produto sem `Number` que não case com a lista de inclusão também fica de fora. A lista é explícita, então um produto novo fora dela precisa de decisão antes de entrar.

**`preco_diario`:** uma linha por `productId` e `subTypeName` (acabamento) em cada dia do raw de preços.
- `data` = data da chave do raw (`data=AAAA-MM-DD`), não a data de execução.
- `market_price`, `low_price`, `mid_price`, `high_price` vêm dos campos de mesmo nome. Nulo continua nulo, nunca zero.
- `chave_raw` = chave do objeto de origem.

**`cambio_diario`:** uma linha por dia com boletim `Fechamento PTAX` no raw da PTAX. Abertura e Intermediário são descartados. Dias sem boletim (fim de semana, feriado) não geram linha.
- `data` = data do boletim, `cotacao_compra` = `cotacaoCompra`, `cotacao_venda` = `cotacaoVenda`, `data_hora_cotacao` = `dataHoraCotacao`.

**`cdi_diario`:** uma linha por dia. O raw do CDI traz uma janela de 7 dias por execução, então o mesmo dia pode aparecer em vários raws.
- Regra de escolha: a taxa de cada dia vem do **primeiro raw em que ele apareceu**. Se um raw posterior trouxer valor diferente para o mesmo dia, o valor anterior é mantido e a divergência entra no log.
- `data` vem de `dd/mm/aaaa`; `taxa_dia` vem de `valor`, convertido para número.

## Validação e quarentena

- Cada registro passa pelo modelo Pydantic da sua tabela antes de entrar na silver.
- Um registro que falha vai para a quarentena, com o campo, o valor e o motivo do erro.
- Contagem de registros válidos e de quarentena aparece no log ao fim da execução, por tabela.
- Quarentena não entra na silver. Nada é inventado para preencher o campo que falhou.

## Reconstrução

- Cada execução lê **todo** o `raw/` disponível e reescreve as cinco tabelas. Não há estado entre execuções.
- Por ser uma reconstrução completa, duas execuções seguidas produzem os mesmos arquivos.
- A escrita usa schemas pyarrow explícitos, então nenhuma coluna muda de tipo entre execuções.

## Agendamento

- O workflow `.github/workflows/coleta.yml` ganha um passo `uv run python -m silver` depois de `uv run python -m coleta`.
- Se a coleta falhar, a silver ainda roda, porque reconstrói a partir do que existe. Assim, a falha da coleta não impede a silver de refletir os dias anteriores.

## Testing Strategy

- **Unitários** (`tests/unit/`, sem rede e sem S3):
  - cada modelo Pydantic aceita o formato real e rejeita tipos errados
  - `cambio_diario` descarta Abertura e Intermediário e não gera linha em fim de semana (amostra `ptax_sabado.json`)
  - `cdi_diario` escolhe o primeiro raw em que o dia apareceu
  - `produto` usa a versão mais recente do raw
  - `preco_diario` mantém nulo como nulo
  - registro inválido vai para a quarentena com motivo
  - schemas pyarrow geram os tipos do contrato
- **Integração** (`tests/integration/`, marcado `integration`): reconstrução a partir do raw real da coleta, em pasta local.
- Cobertura mínima de 80% em `silver/`.

## Boundaries

- **Always:**
  - gravar exatamente os nomes e tipos do contrato
  - manter nulo como nulo
  - registrar cada rejeição na quarentena com o motivo
  - ler o `raw/` sem alterá-lo
- **Ask first:**
  - adicionar dependências além das duas listadas acima
  - mudar nome, tipo ou grão de qualquer coluna do contrato
  - gravar um arquivo novo no `raw/`, por exemplo o de grupos (ver Open Questions)
  - mudar o horário ou o passo do workflow
- **Never:**
  - escrever na silver um valor que não veio do raw
  - converter nulo em zero
  - usar o bucket `tcg` nos testes (testes usam `moto` ou pasta temporária)
  - usar `Abertura` ou `Intermediário` como cotação de fechamento

## Success Criteria

1. `uv run python -m silver --origem ./dados --destino ./dados_silver` gera as cinco tabelas com as colunas mínimas, nomes e tipos do contrato.
2. Duas execuções seguidas geram arquivos idênticos.
3. Um `market_price` nulo no raw aparece como nulo na silver, e não entra em média nem em variação.
4. A tabela `cambio_diario` tem uma linha por dia útil com `Fechamento PTAX`, e nenhuma linha em 10/10, 11/10 ou 12/10 quando não houve boletim.
5. A tabela `cdi_diario` tem uma linha por dia, sem duplicatas, e a taxa de cada dia é a da primeira publicação.
6. Registro inválido aparece na quarentena com o motivo, e a contagem por tabela aparece no log.
7. A silver contém só dados que existem no raw. Nenhum dia é preenchido sem fonte.
8. O workflow roda a silver depois da coleta, sem alterar o que já funciona.

## Out of Scope (Deferred)

- **Gold e modelo dimensional:** pertence ao módulo `gold`, que vem depois da silver.
- **Conversão para reais:** pertence ao `gold`, com `ASOF JOIN`. A silver guarda só as cotações.
- **Histórico anterior à coleta:** é o "ir além" do documento.
- **Reprocessamento incremental:** a V1 reconstrói tudo. Só vale trocar se a reconstrução ficar lenta, o que não é esperado com o volume da coleção.

## Decisões do aluno (2026-11-28)

1. **Fonte da `colecao`:** aprovado. O `coleta` passa a gravar `raw/tcgplayer/group_id=23237/data=AAAA-MM-DD/groups.json`, com a resposta de `https://tcgcsv.com/tcgplayer/3/groups`. É uma mudança do raw, então há um delta na SPEC-coleta antes do código.
2. **`responsavel`:** `De Lucca`.
3. **Acessórios:** ficam fora da silver. Nenhum valor `acessorio` é criado no contrato. Opção (c) escolhida.
4. **Quarentena:** aprovado, caminho `quarentena/silver/<tabela>/group_id=23237/data=AAAA-MM-DD/registros.json`.
5. **Dependências:** `pydantic` e `pyarrow` aprovados.
6. **Workflow:** a silver roda no `coleta.yml`, depois da coleta.

## Pendente antes do plano

- Confirmar a regra de selado listada em "Regras de transformação". Ela classifica os 41 produtos da amostra, e eu preciso que você valide a lista.

## Open Questions

1. A regra de selado está correta? Algum item da lista deveria mudar de lado (por exemplo, `Display`, `Blooming Waters Premium Collection` ou os bundles de varejo)?
