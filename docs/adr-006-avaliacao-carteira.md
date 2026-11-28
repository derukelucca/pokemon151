# ADR 006: Avaliação diária das carteiras e leitura da gold

Status: accepted (2026-11-28)
Complementa: `docs/adr-005-carteiras.md` (regras de montagem)

## Decisões

1. **Valor de liquidação.** Cada carteira de cartas e selados vale unidades × `market_price` do dia × (1 − taxa de venda) × PTAX de compra do dia, mais o caixa. É o que o colecionador receberia em reais se vendesse tudo naquele dia.
2. **Taxa de venda: 15%, com resultado também sem a taxa.** A linha da tabela de saída tem a coluna `taxa_venda`. Para cada carteira e dia, há uma linha com 15% e uma com 0%. O dashboard mostra as duas.
3. **Compra pela venda, venda pela compra.** Compra-se dólar pela PTAX de venda do primeiro dia. Recebe-se pela PTAX de compra de cada dia.
4. **Caixa rende CDI em dia útil.** O fator é o produto de (1 + taxa DI / 100) sobre os dias úteis após o primeiro dia, com juros compostos. Sábado, domingo e feriado não rendem, porque a taxa do dia é zero.
5. **Preço ausente usa o último observado.** A linha do dia é marcada em `dias_preco_carregado`. Nada é gravado na silver ou na gold.
6. **Métricas no próprio arquivo.** Além das colunas do contrato, a saída traz `excesso_cdi`, `perda_maxima` e `dias_preco_carregado`, como colunas extras, que o contrato permite. Todas são calculadas até o dia de cada linha.
7. **Leitura da gold sem inferência de partição.** O caminho dos arquivos tem `group_id=23237`. O DuckDB, por padrão, lê esse trecho como coluna de partição, e ele sobrescreve a coluna `group_id` do próprio arquivo. Com isso, produtos de outras coleções que estão no mesmo arquivo ficavam com grupo 23237. Essa leitura foi corrigida com `hive_partitioning=false`, e um teste de regressão reproduz o caso.

## Consequências

- No primeiro dia, as carteiras de cartas e selados aparecem abaixo de R$ 1.000 por causa da taxa de venda. Isso é o efeito da hipótese de 15%, e não uma queda de preço.
- A carteira `cesta_raras` deve ficar quase toda em caixa, porque as cartas de maior preço custam mais que R$ 100 cada. O dashboard deve explicar esse resultado.
- A gold tem a mesma leitura que a carteira usa, e a correção de `hive_partitioning` também foi aplicada às views da silver na gold.

## Alternativas consideradas

- **Valor de liquidação sem taxa:** descartado como métrica principal, porque o colecionador de fato perde a taxa ao vender. Ela entra como linha separada.
- **Caixa rendendo CDI em todos os dias:** descartado, porque o desafio pede dia útil.
