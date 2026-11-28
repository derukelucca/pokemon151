# ATAM: pipeline de cartas Pokémon como ativo de coleção

Data da avaliação: 28/11/2026. Sistema: pipeline diário da coleção SV: Scarlet & Violet 151 (groupId 23237), com coleta, silver, gold, carteiras, dashboard e observabilidade.

Os cenários abaixo são avaliados contra o que está implementado hoje. Quando a medida depende de uma execução que ainda não aconteceu, o estado é `pendente` e a razão diz qual.

## 1. Objetivos de negócio e persona

A persona é um colecionador que compra cartas e produtos selados para guardar e quer saber onde o dinheiro rende mais. As perguntas que o sistema responde:

- **P1.** Quais cartas mais valorizaram e desvalorizaram?
- **P2.** O selado guardou valor melhor que as cartas avulsas?
- **P3.** Qual coleção da turma valorizou mais?
- **P4.** Onde está concentrado o valor de cada coleção?
- **P5.** Quais cartas deram mais retorno para o risco?
- **DES.** O desafio: cinco carteiras de R$ 1.000 por aluno, avaliadas pelo valor de liquidação.

Atributos de qualidade que o pipeline precisa sustentar, em ordem de prioridade:

1. **Continuidade da série.** Um dia sem coleta não se recupera depois, porque a fonte só devolve o preço do dia.
2. **Corretude do contrato.** A silver é lida pela gold de toda a turma. Um tipo errado de um aluno quebra a leitura de todos.
3. **Reprodutibilidade.** Duas execuções sobre os mesmos dados geram os mesmos arquivos.
4. **Detecção de falha.** Uma falha precisa aparecer em algum lugar que alguém olha.
5. **Segurança.** As credenciais do bucket e do Datadog não vão para o repositório.
6. **Custo.** Zero custo de infraestrutura para a turma.

## 2. Utility tree

| Atributo | Refinamento | Cenário | Prioridade |
|---|---|---|---|
| Continuidade | Coleta de falha de fonte | C-01, C-02 | alta |
| Continuidade | Dia sem coleta detectado | C-05 | alta |
| Corretude | Colega grava arquivo fora do contrato | C-04 | alta |
| Corretude | Lacuna de câmbio em feriado | C-03 | média |
| Reprodutibilidade | Reprocessamento idêntico | C-06 | média |
| Segurança | Chave exposta | C-07 | alta |
| Sensibilidade | Taxa de venda diferente de 15% | C-08 | média |
| Observabilidade | Falha visível em produção | C-09 | média |
| Usabilidade | Dashboard sem dados ou com dados parciais | C-10 | média |

## 3. Cenários de seis partes

Fonte, Estímulo, Artefato, Ambiente, Resposta, Medida. O estado diz se a medida foi atingida hoje.

**C-01. Falha de fonte na coleta (continuidade, alta).**
- Fonte: agendador do GitHub Actions.
- Estímulo: o TCGCSV responde 503 na execução das 21h UTC.
- Artefato: coletor diário (`coleta/http.py`, `coleta/__main__.py`).
- Ambiente: operação normal, com a série já acumulada no bucket.
- Resposta: o coletor repete com espera crescente e registra a falha. As outras fontes continuam.
- Medida: a coleta do dia é gravada ou aparece como `falhou` no log e no evento de execução; nenhuma linha é inventada.
- Estado: **atendido**. Testes `test_5xx_e_repetido_com_espera_exponencial`, `test_5xx_depois_de_tres_tentativas_levanta_erro` e `test_falha_em_uma_fonte_nao_para_as_outras`. O evento `resultado=falha` aparece no Datadog (RF1).

**C-02. Erro de rede persistente (continuidade, alta).**
- Fonte: agendador.
- Estímulo: a conexão cai durante a coleta de preços.
- Artefato: `coleta/http.py`.
- Resposta: três tentativas, depois o erro é propagado para a etapa.
- Medida: o código de saída é `1`, o dia fica como `falhou`, e o alerta de etapa com falha dispara (monitor `Coleção 151: etapa com falha`).
- Estado: **parcial**. O código de saída e o evento são testados. O disparo do monitor não foi observado.

**C-03. Câmbio em feriado (corretude, média).**
- Fonte: calendário do BCB.
- Estímulo: o dia é feriado nacional sem boletim da PTAX.
- Artefato: `coleta/bcb.py`, `silver/transformar.py`.
- Resposta: a lista vem vazia e a silver não cria linha para o dia.
- Medida: nenhuma linha em `cambio_diario` para o feriado; a gold usa a cotação do dia útil anterior.
- Estado: **parcial**. Sábado e domingo são testados. Não há teste para feriado.

**C-04. Colega grava arquivo fora do contrato (corretude, alta).**
- Fonte: silver de outro grupo no bucket compartilhado.
- Estímulo: um colega grava `market_price` como texto, ou com colunas diferentes.
- Artefato: `gold/entrada.py`.
- Ambiente: silver de várias coleções lidas pela gold.
- Resposta: a gold verifica o schema de cada arquivo, ignora o que não confere e registra no log.
- Medida: a gold continua gerando as tabelas da turma, e o arquivo aparece como ignorado. Colunas extras do contrato são aceitas.
- Estado: **atendido**. `test_arquivo_com_schema_errado_nao_derruba_a_gold`, `test_arquivo_com_schema_errado_fica_de_fora_e_aparece_no_log` e `test_colunas_extras_do_contrato_sao_aceitas`. O número de arquivos ignorados vai para o Datadog (`arquivos_ignorados`).

**C-05. Dia sem coleta (continuidade, alta).**
- Fonte: agendador.
- Estímulo: a execução das 21h não acontece ou não termina com sucesso.
- Artefato: monitor `Coleção 151: coleta sem dados do dia`.
- Ambiente: produção (`env:prod`).
- Resposta: às 22h UTC, o monitor verifica se houve um evento `resultado=ok` de coleta nas últimas duas horas e dispara se não houve.
- Medida: o aluno é avisado no mesmo dia.
- Estado: **pendente**. O monitor foi criado pela API. A primeira avaliação é hoje às 22h UTC, e o disparo real ainda não foi observado.

**C-06. Reprocessamento (reprodutibilidade, média).**
- Fonte: operador.
- Estímulo: o aluno roda silver e gold de novo sobre o mesmo raw.
- Artefato: `silver/__main__.py`, `gold/__main__.py`.
- Resposta: a reconstrução é completa e determinística.
- Medida: arquivos idênticos byte a byte; nenhuma linha duplicada.
- Estado: **atendido**. `test_duas_execucoes_geram_arquivos_identicos` (silver e gold) e `test_reconstroi_com_dados_reais_e_e_idempotente` com os dados reais.

**C-07. Chave de API exposta (segurança, alta).**
- Fonte: quem tem acesso ao repositório.
- Estímulo: uma chave de API vai para um commit.
- Artefato: repositório e histórico do git.
- Resposta: a chave é removida, rotacionada e o histórico é reescrito se necessário.
- Medida: nenhuma chave em nenhum arquivo do projeto, e o `.gitignore` cobre `.env`.
- Estado: **atendido**. A varredura de 28/11 não encontrou as chaves nos arquivos do projeto. A chave do Datadog fica em variável de ambiente e em secret. A rotação não foi necessária.

**C-08. Mudança da taxa de venda (sensibilidade, média).**
- Fonte: o aluno.
- Estímulo: a taxa de venda muda de 15% para outro valor.
- Artefato: `carteira/avaliacao.py`, `dashboard/perguntas.py`.
- Resposta: a taxa é parâmetro; o placar mostra o resultado com a taxa e sem ela.
- Medida: o placar muda de forma previsível.
- Estado: **atendido**. `test_taxa_de_venda_zero_remove_o_desconto` e `test_placar_compara_selado_com_cdi_e_cesta_com_dolar`.

**C-09. Falha visível em produção (observabilidade, média).**
- Fonte: pipeline.
- Estímulo: uma etapa levanta exceção.
- Artefato: `observabilidade/execucao.py`.
- Resposta: o evento é enviado com `resultado=falha` e a exceção é relançada para o pipeline.
- Medida: o evento chega ao Datadog e aparece no painel de execuções.
- Estado: **parcial**. O evento é testado (`test_excecao_envia_falha_e_relanca`). A chegada ao Datadog foi observada só para execuções locais com `env:dev`.

**C-10. Dashboard com dados parciais (usabilidade, média).**
- Fonte: aluno abrindo o dashboard.
- Estímulo: há menos de dois dias de dados, ou a gold está vazia.
- Artefato: `dashboard/app.py`, `dashboard/perguntas.py`.
- Resposta: cada pergunta mostra a mensagem de dados insuficientes, sem quebrar.
- Medida: a aplicação abre sem exceção e mostra as seis seções.
- Estado: **atendido**. `test_sem_dados_mostra_as_secoes_com_mensagem_e_nao_quebra`. Esse teste encontrou um erro real, corrigido antes do commit.

## 4. Riscos

| ID | Risco | Probabilidade | Impacto | Mitigação atual | Ação pendente |
|---|---|---|---|---|---|
| R-01 | O dia 27/11 foi coletado em 28/11, de manhã, a partir do snapshot das 20h UTC do dia 27 (confirmado por `Last-Modified`). | certa (já ocorreu) | baixo | Registrado como lacuna de horário. O preço é do snapshot de 27/11. | Declarar no README, na tabela de lacunas. |
| R-02 | O CDI de 27/11 só foi publicado depois. | certa (já ocorreu) | baixo | A janela de 7 dias e a regra de primeira publicação cobrem o atraso. | Declarar no README. |
| R-03 | O GitHub Actions pode atrasar a execução das 21h em minutos ou horas. | média | médio | O monitor de coleta às 22h UTC aguarda uma hora. | Acompanhar as primeiras execuções. |
| R-04 | A silver é compartilhada com os colegas. Um schema errado quebra a leitura de alguém. | média | alto | Checagem de schema por arquivo na gold (C-04). | Revisar a silver de cada colega antes da entrega. |
| R-05 | A taxa de venda de 15% é uma hipótese. | alta | médio | O placar mostra com e sem taxa (C-08). | Explicar a hipótese na entrega. |
| R-06 | Preço ausente carregado do último dia observado pode parecer preço real. | média | médio | A coluna `dias_preco_carregado` é visível no placar. | Nenhuma. |
| R-07 | O dashboard roda só na máquina do aluno. Sem hospedagem, a turma não o vê. | certa | baixo | Decisão do aluno, registrada no ADR 007. | Nenhuma. |
| R-08 | A imagem da carta ao passar o cursor não existe no Streamlit nativo. | certa | baixo | Imagem numa coluna da tabela, com o link para o TCGplayer. | Registrar na entrega. |
| R-09 | Os eventos de teste enviados antes da fixture não têm `env`, e não aparecem com o filtro ativo. | certa (já ocorreu) | baixo | O filtro `env` exclui esses eventos. | Nenhuma: expiram pela retenção. |

## 5. Pontos de sensibilidade

- **Taxa de venda (15%).** Muda o valor de liquidação de todas as carteiras de cartas e de selados. Um ponto de taxa altera o placar, e a mudança é proporcional ao valor da posição. Por isso o placar mostra o resultado com e sem taxa.
- **PTAX de compra e de venda.** A carteira usa a compra para o dólar e a venda para o placar. A diferença entre as duas entra no resultado.
- **Janela de 7 dias do CDI.** Com uma janela menor, o CDI de um dia útil pode faltar na chave do dia seguinte.
- **Preço do dia e snapshot das 20h UTC.** O TCGCSV atualiza por volta de 20h UTC. O job roda às 21h. Um preço gravado antes da atualização seria o do dia anterior, com a data de hoje. A regra é não gravar essa combinação.

## 6. Trade-offs

**T-01. Batch diário em vez de streaming.** A persona consulta preços uma vez por dia, e a fonte muda uma vez por dia. Uma fila como RabbitMQ não reduziria nenhuma latência que a persona perceba, e custaria operação. Decisão: batch diário no GitHub Actions (ADR-002).

**T-02. Reconstrução completa da silver e da gold em vez de incremental.** O volume é pequeno: uma coleção de cerca de 230 selados e cartas, com um preço por dia. A reconstrução é mais simples e idempotente. Quando a série ficar grande o suficiente para a reconstrução ser lenta, o custo passa a ser relevante, e a troca fica registrada como ADR futuro.

**T-03. Streamlit em vez de Plotly.** Plotly não foi aprovado como dependência. Streamlit cobre as cinco perguntas e o placar. Custo: sem imagem ao passar o cursor (R-08).

**T-04. Observabilidade por HTTP em vez de agente ou biblioteca cliente.** O pipeline roda no GitHub Actions, sem máquina própria onde instalar um agente. A biblioteca cliente exigiria dependência nova. Custo: o envio é código próprio, com retry e testes.

**T-05. Gold tolerante a colegas.** Um arquivo de colega com schema errado é ignorado, e não derruba a gold. Custo: a turma pode ter uma tabela incompleta sem que o aluno perceba. A contagem de arquivos ignorados vai para o Datadog para tornar isso visível.

**T-06. Carteira composta só com dados do primeiro dia.** Garante que a composição não muda depois (CAR-02). Custo: a carteira não reage a informações novas, o que é o comportamento esperado para o desafio.

## 7. Resultados da avaliação

| Cenário | Estado | Pendência |
|---|---|---|
| C-01 Falha de fonte | atendido | Nenhuma |
| C-02 Erro de rede persistente | parcial | Observar o disparo do monitor de falha |
| C-03 Câmbio em feriado | parcial | Teste para feriado |
| C-04 Schema fora do contrato | atendido | Nenhuma |
| C-05 Dia sem coleta | pendente | Primeira avaliação do monitor: hoje, 22h UTC |
| C-06 Reprocessamento | atendido | Nenhuma |
| C-07 Chave exposta | atendido | Nenhuma |
| C-08 Taxa de venda | atendido | Nenhuma |
| C-09 Falha visível | parcial | Observar o evento de falha no Datadog com `env:prod` |
| C-10 Dados parciais | atendido | Nenhuma |

Pontos de atenção principais: a primeira execução automática do workflow (21h UTC de 28/11) ainda não aconteceu. Enquanto ela não rodar, a continuidade em produção (C-01, C-02, C-05) não é verificada no ambiente real.

## 8. Decisões que sustentam a avaliação

- ADR-001: cron no Railway (substituído).
- ADR-002: GitHub Actions para a coleta diária.
- ADR-003: silver com contrato e quarentena.
- ADR-004: gold com ASOF JOIN e leitura de várias coleções.
- ADR-005: carteiras do desafio.
- ADR-006: avaliação das carteiras.
- ADR-007: dashboard em Streamlit.
- ADR-008: observabilidade com Datadog por API HTTP, com ambiente dev e prod.

Matriz de rastreabilidade: `docs/rastreabilidade.md`.
