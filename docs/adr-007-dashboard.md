# ADR 007: Dashboard em Streamlit com cálculos fora da interface

Status: accepted (2026-11-28)
Spec: `specs/SPEC-dashboard.md`

## Decisões

1. **Streamlit, só na máquina do aluno.** O dashboard roda com `uv run streamlit run dashboard/app.py`. Não é publicado em hospedagem, por decisão do aluno.
2. **Dependência única: `streamlit`.** Plotly não foi aprovado. Os gráficos usam os nativos do Streamlit: linhas, barras empilhadas a 100% (`stack="normalize"`) e dispersão.
3. **Cálculos fora da interface.** `dashboard/perguntas.py` calcula as cinco perguntas e o placar a partir de dados simples. Assim, os cálculos são testados sem abrir o Streamlit. A interface só monta tabelas e gráficos.
4. **Leitura sem inferência de partição.** O caminho dos arquivos tem `group_id=...`, e o DuckDB trataria esse trecho como coluna de partição, sobrescrevendo a coluna do próprio arquivo. As leituras usam `hive_partitioning=false`, como na carteira. Um teste reproduz o caso.
5. **Valores em reais, chave em dólar.** Todo valor em reais usa a cotação de venda do dia. As tabelas trazem o preço em dólar, para que a lista não mude quando o câmbio muda.
6. **Dados insuficientes são uma mensagem, não um gráfico vazio.** Com menos de dois dias de coleta, as perguntas de variação mostram a mensagem.
7. **Ranking de altas e quedas separado pelo sinal.** Uma carta não aparece nos dois rankings. Ela entra em altas se o retorno é zero ou positivo, e em quedas se é negativo.
8. **Menor perda máxima.** A pergunta "qual coleção teve a carteira com menor perda máxima" é respondida com a carteira de menor perda entre todas as coleções e carteiras.

## Limitações conhecidas

- **Imagem da carta ao passar o cursor.** O Streamlit nativo não tem essa interação no gráfico de dispersão. A imagem aparece numa coluna da tabela, com o link para o TCGplayer. A spec prevê a interação, e essa diferença fica registrada.
- **Pergunta 2 com soma de cartas.** Quando uma carta não tem preço em um dia, a soma daquele dia considera só as cartas com preço. Isso pode puxar o índice para baixo sem indicar que faltou dado. Fica registrado como limitação, com a regra de ausência da spec.

## Consequências

- Hoje a gold tem um único dia de coleta, então as perguntas de variação aparecem com a mensagem de dados insuficientes. Elas passam a mostrar dados conforme a coleta acumula dias.
- A leitura depende das credenciais S3 para o modo do bucket. No modo local, basta apontar as pastas.

## Alternativas consideradas

- **Plotly:** descartado, porque não foi aprovado como dependência.
- **Publicar em hospedagem:** descartado pelo aluno.
- **Cálculos dentro das funções do Streamlit:** descartado, porque dificultaria os testes.
