# Plano técnico: módulo `dashboard`

Spec: `specs/SPEC-dashboard.md` (approved 2026-11-28)
Status: proposed

## Componentes

| Arquivo | Papel | Depende de |
|---|---|---|
| `dashboard/dados.py` | Lê a gold e as carteiras de todas as coleções (S3 ou pasta local), com cache do Streamlit | gold, carteira |
| `dashboard/perguntas.py` | Cálculos das cinco perguntas e do placar, sem Streamlit | dados |
| `dashboard/graficos.py` | Monta os gráficos nativos do Streamlit a partir dos cálculos | perguntas |
| `dashboard/app.py` | Interface: filtros, navegação entre as perguntas e o placar, mensagens de dados insuficientes | todos |

## Ordem de implementação

1. **Scaffold e dependência:** `streamlit` via `uv add`, pacote `dashboard/`.
2. **Leitura:** `dados.py` com gold e carteiras de todas as coleções, local e S3.
3. **Pergunta 1:** variação em reais, decomposição em carta, câmbio e cruzado, rankings de dez.
4. **Perguntas 2 e 3:** índice base 100 do selado contra as cartas, e do valor das coleções contra a PTAX.
5. **Perguntas 4 e 5:** participação por raridade e cartas que somam 80%; retorno contra volatilidade em reais.
6. **Placar:** as cinco carteiras de cada aluno, e o resumo da turma.
7. **Interface:** `app.py` com filtros, gráficos e as mensagens quando há menos de dois dias.
8. **Integração e documentação:** dashboard a partir da gold real, ADR 007, README.

## Riscos e mitigação

| Risco | Mitigação |
|---|---|
| Só há um dia de dados hoje, e as perguntas de variação ficam vazias | Mensagem clara de dados insuficientes, testada. |
| Streamlit sem o gráfico de barras empilhadas a 100% | Verificar na versão instalada. Se faltar, representar com barras normalizadas calculadas no código. |
| Código de cálculo misturado com a interface | Cálculos ficam em `perguntas.py`, testados sem Streamlit. |
| Recalcular tudo a cada interação e ficar lento | Cache do Streamlit nas leituras, e cálculos feitos sobre a gold já agregada. |
| Preço ausente tratado como zero | Testes de nulo para as perguntas 1, 3 e 5. |
| Leitura da gold com a inferência de partição do DuckDB | Usar `hive_partitioning=false`, como na carteira. |

## Checkpoints

- Após o passo 2: as tabelas leem de todas as coleções e da carteira de todos os alunos.
- Após o passo 5: as cinco perguntas batem com contas à mão em um caso sintético.
- Após o passo 7: `uv run streamlit run dashboard/app.py` abre sem erro com os dados locais.
- Após o passo 8: o dashboard a partir da gold real mostra as cinco perguntas e o placar, ou a mensagem de dados insuficientes.

## Fora deste plano

- Publicação em hospedagem (decisão do aluno: só na máquina).
- Previsão de preço e recomendação de compra.
- Alertas de variação diária.

## Diagrama C4 (componentes)

```mermaid
C4Component
  Container_Boundary(dashboard, "dashboard") {
    Component(app, "app", "Streamlit", "Seções e abas, uma por pergunta, mais o placar e a origem")
    Component(dados, "dados", "DuckDB", "Lê gold e carteira em listas de registros")
    Component(perguntas, "perguntas", "Python", "Cálculos das cinco perguntas, do placar e do caminho até o bruto")
    Component(graficos, "graficos", "pandas", "Tabelas e gráficos prontos para o Streamlit")
  }
  ContainerDb_Ext(gold_s3, "gold/", "S3 Parquet", "Entrada")
  ContainerDb_Ext(carteira_s3, "carteira/", "S3 Parquet", "Entrada")
  Rel(app, dados, "Carrega")
  Rel(app, perguntas, "Calcula com")
  Rel(app, graficos, "Monta com")
  Rel(dados, gold_s3, "Lê")
  Rel(dados, carteira_s3, "Lê")
```
