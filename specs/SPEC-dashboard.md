# Spec: Dashboard (módulo `dashboard`) — V1

Status: approved (2026-11-28)
Módulo: `dashboard` (ver `specs/capability-map.md`)
Depende de: `gold` (implementado), `carteira` (implementado)
Coleção principal: SV: Scarlet & Violet 151, groupId 23237

## Objective

Aplicação em Streamlit que responde às cinco perguntas do documento da disciplina e mostra o placar da carteira do desafio. O colecionador usa o dashboard para decidir onde o dinheiro rende mais. Todo valor é em reais, com a chave para ver em dólar. O dashboard mostra evidência do que aconteceu no período. Ele não faz previsão nem recomenda compra.

Sucesso: o aluno abre o dashboard, escolhe a coleção principal e vê as cinco perguntas com imagens das cartas e links para o TCGplayer. Vê também o placar da turma, com as cinco carteiras de todos os alunos.

## Tech Stack

- Python 3.15, `uv`, `ruff`, `pytest`
- Streamlit para a interface e para os gráficos (nativos do Streamlit)
- DuckDB, com `httpfs`, para ler a gold e a carteira do bucket, como nos módulos anteriores

Nova dependência: `streamlit`. Plotly não foi aprovado, então os gráficos usam os nativos do Streamlit.

## Commands

```
Test:        uv run pytest
Test (unit): uv run pytest tests/unit
Lint:        uv run ruff check . && uv run ruff format --check .
Dashboard:   uv run streamlit run dashboard/app.py
Local:       uv run streamlit run dashboard/app.py -- --origem ./dados_gold --carteira ./dados_carteira
```

Sem argumentos, o dashboard lê a gold e as carteiras do bucket `tcg`, com as variáveis `S3_*`.

## Project Structure

```
dashboard/
  app.py          → Streamlit: layout, filtros, navegação entre as perguntas
  dados.py        → leitura da gold e das carteiras (S3 ou pasta local), com cache
  perguntas.py    → cálculo de cada pergunta, sem Streamlit (testável)
  graficos.py     → gráficos nativos do Streamlit de cada pergunta
tests/
  unit/           → cálculos de cada pergunta com dados sintéticos
  integration/    → dashboard a partir da gold real
```

Os cálculos ficam em `perguntas.py`, fora do Streamlit, para que sejam testados sem abrir a interface.

## Filtros

- **Coleção principal:** a coleção do aluno (23237). Perguntas 1, 2 e 4 usam só ela.
- **Preço mínimo em dólar:** filtro global. Usa o preço em dólar, para que a lista de cartas não mude quando o câmbio muda. Padrão: US$ 1 para a pergunta 1, US$ 5 para a pergunta 5.
- **Período:** do primeiro ao último dia disponível.

Cartas com raridade `Code Card` não entram nas perguntas 1, 3 e 4. Essas cartas já ficam fora da silver.

## As cinco perguntas

**1. Quais cartas da minha coleção mais valorizaram e quais mais desvalorizaram?**
- Métrica: variação percentual em reais entre o primeiro e o último dia, por carta e acabamento. Só cartas com preço de pelo menos US$ 1 no primeiro dia.
- Decomposição: `(1 + r_brl) = (1 + r_usd) × (1 + r_cambio)`, com efeito da carta (`r_usd`), efeito do câmbio (`r_cambio`) e efeito cruzado.
- Visualização: dois rankings de dez cartas (maiores altas e maiores quedas), com imagem, preço inicial e atual em reais, e a variação dividida nas três partes.

**2. Na minha coleção, o produto selado guardou valor melhor que as cartas avulsas?**
- Métrica: índice base 100 no primeiro dia. Duas séries: média dos selados e soma dos preços das cartas de raridade Double Rare em diante. Ordem de raridade: Double Rare, Ultra Rare, Illustration Rare, Special Illustration Rare, Hyper Rare.
- Visualização: gráfico de linhas com os dois índices no tempo.

**3. Qual coleção da turma valorizou mais no período?**
- Métrica: valor da coleção no dia em reais, que é a soma do `market_price_brl` de um exemplar de cada carta, em índice base 100, por coleção. A PTAX entra no mesmo gráfico, também em índice base 100.
- Visualização: gráfico de linhas com uma linha por coleção, a da aluno destacada.

**4. Onde está concentrado o valor de cada coleção?**
- Métrica: participação de cada raridade no valor total da coleção no último dia, e o número de cartas que somam 80% do valor.
- Visualização: barras empilhadas a 100% por coleção, com a contagem de cartas ao lado.

**5. Quais cartas da turma deram mais retorno para o risco assumido?**
- Métrica: retorno no período contra volatilidade (desvio-padrão dos retornos diários), para cartas de pelo menos US$ 5 no primeiro dia.
- Visualização: dispersão risco × retorno, com cor por coleção e a imagem da carta ao passar o cursor.

**Desafio: placar da carteira**
- Tabela com as cinco carteiras de cada aluno: retorno acumulado, excesso sobre o CDI, perda máxima e dias com preço carregado. Mostra as duas linhas, com e sem a taxa de venda.
- Resumo da turma: em quantas coleções o selado ganhou do CDI, em quantas a cesta de raras ganhou do dólar parado, e qual coleção teve a carteira com menor perda máxima.

## Regras de cálculo

- Todo valor em reais usa `market_price_brl` da gold, com a cotação de venda do próprio dia ou do dia útil anterior.
- Retornos diários para a pergunta 5 usam o preço em reais, para ficar consistente com as outras perguntas.
- Preço ausente não é zero. Um dia sem preço fica fora do cálculo do retorno, e não é preenchido.
- Quando há menos de dois dias de dados, as perguntas que dependem de variação mostram uma mensagem clara, em vez de um gráfico vazio.

## Boundaries

- **Always:**
  - mostrar a unidade e a data de cada valor
  - mostrar a chave para ver em dólar nas perguntas em reais
  - mostrar a mensagem quando não há dados suficientes
- **Ask first:**
  - adicionar dependências além de `streamlit`
  - publicar o dashboard fora da máquina do aluno
  - mudar um filtro padrão
- **Never:**
  - recomendar compra ou prever preço
  - preencher preço ausente com zero
  - ler dados gravando algo no bucket

## Success Criteria

1. `uv run streamlit run dashboard/app.py` abre sem erro com os dados locais.
2. As cinco perguntas e o placar mostram dados, ou a mensagem de dados insuficientes.
3. A decomposição da pergunta 1 fecha dentro de 1e-9 para cada carta.
4. Na pergunta 3, o índice de cada coleção é 100 no primeiro dia.
5. Na pergunta 4, o número de cartas que somam 80% é calculado sobre o valor do último dia.
6. Na pergunta 5, só entram cartas com pelo menos US$ 5 no primeiro dia.
7. Cartas com `Code Card` não aparecem nas perguntas 1, 3 e 4.
8. Todo valor em reais traz a data e a unidade.

## Out of Scope (Deferred)

- **Previsão de preço e recomendação de compra:** o documento proíbe.
- **Preço no Brasil ou por condição da carta:** a fonte não publica esses dados.
- **Alertas de variação diária:** é o "ir além".
- **Publicação pública:** depende de decisão da turma.

## Decisões do aluno (2026-11-28)

1. **Dependências:** `streamlit` aprovado. Plotly não foi mencionado, e fica de fora.
2. **Volatilidade (pergunta 5):** em reais.
3. **Índice da pergunta 2:** confirmado, como o documento descreve.
4. **Publicação:** só na máquina do aluno. Sem hospedagem.

## Open Questions

Nenhuma.
