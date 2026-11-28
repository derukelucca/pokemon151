# ADR 004: Gold em DuckDB sobre a silver de todas as coleções

Status: accepted (2026-11-28)

## Contexto

A gold é o modelo dimensional que alimenta o dashboard e a carteira do desafio. Precisa de um esquema estrela, de conversão para reais com a cotação do próprio dia e de leitura da silver dos colegas. O documento da disciplina pede DuckDB com `httpfs`, como na Aula 04.

## Decisões

1. **DuckDB com `httpfs`.** A gold lê e grava Parquet no bucket por `httpfs`, sem baixar nada para o disco. O endpoint da turma usa modo *path*, configurado explicitamente (`s3_url_style = 'path'`). Isso foi validado com uma leitura real.
2. **Gold lê a silver de todas as coleções.** O dashboard de cada aluno enxerga a turma. O curinga é a lista de arquivos do bucket, não um padrão fixo, para que um colega com uma coleção a mais entre sem mudança de código.
3. **Checagem de schema por arquivo, com colunas extras aceitas.** Um arquivo entra na gold se tiver todas as colunas do contrato com os tipos certos. Colunas extras são permitidas, como o contrato prevê. Arquivo que não atende fica de fora e aparece no log. Isso foi necessário na primeira leitura real: um colega acrescentou `direct_low_price` à silver de preços, e uma checagem de igualdade exata teria descartado 10 arquivos válidos.
4. **Cotação de venda para o preço, cotação de compra para a carteira.** O preço do colecionador em reais usa a venda, que é o que ele paga ao comprar.
5. **`ASOF JOIN` com `p.data >= c.data`.** Cada preço usa o boletim do próprio dia ou do dia útil anterior mais próximo. Nunca cotação posterior.
6. **Decomposição cambial fora da tabela.** A gold guarda os valores em dólar, em reais e a cotação aplicada. A decomposição `(1 + r_brl) = (1 + r_usd) × (1 + r_cambio)` é calculada na consulta, para ficar auditável.
7. **Dias desde o lançamento fora da gold.** São calculados na consulta, a partir de `dim_data` e `dim_colecao`, como pede o documento.
8. **Schemas fixos na escrita.** Cada tabela tem um schema pyarrow explícito, e a escrita falha se o schema produzido pela consulta mudar.
9. **Reconstrução completa.** Cada execução relê a silver e reescreve as seis tabelas. Duas execuções seguidas geram arquivos idênticos.

## Consequências

- **Preços sem cotação.** Dias antes do primeiro boletim coletado ficam com `cotacao_aplicada` nula, e não com um valor inventado. Hoje isso afeta apenas 23 a 26/11 na linha do câmbio.
- **Dependência da silver dos colegas.** Um colega que grave a silver com schema errado não derruba a gold, mas fica de fora dela até corrigir. O log mostra o arquivo.
- **Tempo do job.** O workflow instala a extensão `httpfs` a cada execução. Isso aumenta o tempo, mas não quebra.

## Alternativas consideradas

- **Pandas ou Polars em vez de DuckDB:** descartado, porque o documento pede DuckDB e o `ASOF JOIN` nativo é o que garante a regra de cotação.
- **Checagem de igualdade exata do schema:** descartado depois da leitura real, porque contraria o contrato, que permite colunas extras.
- **Gold em pasta fixa de cada aluno:** descartado, porque o dashboard precisa ler a turma inteira.
