# Matriz de rastreabilidade

Gerada a partir dos critérios de sucesso de cada spec em `specs/`, em 28/11/2026. Os IDs são atribuídos aqui, na ordem em que os critérios aparecem em cada spec. O texto de cada requisito é o da spec. Nenhum requisito foi criado para esta matriz.

**Objetivos.** `P1` a `P5`: as cinco perguntas da persona (ver `docs/adr-007-dashboard.md`). `DES`: o desafio das carteiras. `OP`: operação do pipeline e da observabilidade.

**Estados.** `atendido`: há evidência executável ou registrada. `parcial`: há evidência para parte do critério, e a razão diz o que falta. `não atendido`: não há evidência (nenhuma linha está nesse estado hoje).

**Evidências.** Caminhos de teste são relativos à raiz do repositório. Os testes de integração (`tests/integration/`) rodam com `pytest -m integration` e usam os dados reais da turma.

## Coleta diária (`specs/SPEC-coleta.md`)

| ID | Requisito | Objetivo | Decisão | Componente | Evidência | Estado | Razão |
|---|---|---|---|---|---|---|---|
| COL-01 | Após uma execução com sucesso, o bucket `tcg` contém as chaves de `D` com o corpo original. | OP | SPEC-coleta, chave por coleção e data | `coleta/__main__.py`, `coleta/local.py`, `coleta/storage.py` | `tests/unit/test_main.py::test_primeira_execucao_grava_as_quatro_chaves`; `tests/unit/test_local.py::test_grava_corpo_original_e_cria_pastas`; `tests/unit/test_tcgcsv.py::test_produtos_devolve_corpo_original` | atendido | |
| COL-02 | Duas execuções no mesmo `D` deixam exatamente os mesmos objetos, sem versão nova e sem duplicação. | OP | SPEC-coleta, gravação só se ausente | `coleta/storage.py`, `coleta/local.py` | `tests/unit/test_storage.py::test_segunda_gravacao_nao_envia_put`; `tests/unit/test_local.py::test_segunda_gravacao_nao_sobrescreve`; `tests/integration/test_coleta_real.py::test_coleta_duas_vezes_no_mesmo_dia_nao_duplica` | atendido | |
| COL-03 | Uma falha em uma fonte não impede a gravação das outras, e o código de saída reflete a falha. | OP | SPEC-coleta, falha isolada por fonte | `coleta/__main__.py` | `tests/unit/test_main.py::test_falha_em_uma_fonte_nao_para_as_outras` | atendido | |
| COL-04 | Em um sábado, domingo ou feriado, a PTAX grava uma lista vazia e não há erro. | OP | SPEC-coleta, PTAX só em dia útil | `coleta/bcb.py` | `tests/unit/test_bcb.py::test_ptax_sabado_devolve_lista_vazia`; `tests/integration/test_coleta_real.py::test_ptax_sabado_vem_vazia` | parcial | Não há teste para feriado. O sábado e o domingo são cobertos. |
| COL-05 | A chave da janela do CDI contém pelo menos os 7 dias anteriores à data do job. | OP | SPEC-coleta, janela de 7 dias | `coleta/bcb.py`, `coleta/keys.py` | `tests/unit/test_bcb.py::test_janela_cdi_cobre_sete_dias_ate_a_data`; `tests/unit/test_bcb.py::test_cdi_envia_janela_de_sete_dias` | atendido | |
| COL-06 | Todas as requisições ao TCGCSV têm o User-Agent `colecao-151/1.0` e pausa de pelo menos 100 ms. | OP | SPEC-coleta, regras de coleta | `coleta/http.py` | `tests/unit/test_http.py::test_envia_user_agent_proprio`; `tests/unit/test_http.py::test_pausa_minima_entre_chamadas` | atendido | |
| COL-07 | O job roda às 21h UTC todos os dias durante o período de coleta, e um dia perdido aparece no log como `falhou`. | OP | ADR-002 (GitHub Actions substitui o Railway da ADR-001) | `.github/workflows/coleta.yml` (cron `0 21 * * *`), `coleta/__main__.py` | `tests/unit/test_main.py::test_falha_seguida_de_sucesso_no_dia_completa_a_serie` | parcial | O critério cita o Railway, que foi substituído pelo GitHub Actions. O agendamento não foi observado ainda: a primeira execução automática deste workflow é em 28/11, às 21h UTC. |
| COL-08 | Testes unitários passam sem rede e sem credenciais. | OP | SPEC-coleta, estratégia de testes | `tests/unit/` (respx, moto e VCR em `tests/unit/test_tcgcsv_vcr.py`, com `tests/cassettes/tcgcsv_colecao_151.yaml`) | `tests/conftest.py` (remove as chaves do Datadog do ambiente); ADR 009 | parcial | O TCGCSV é reproduzido do cassete com `record_mode="none"`. Respx e moto cobrem o resto. Falta registrar a suíte rodando com a rede desligada. |

## Coleta em modo local (`specs/SPEC-coleta-modo-local.md`)

| ID | Requisito | Objetivo | Decisão | Componente | Evidência | Estado | Razão |
|---|---|---|---|---|---|---|---|
| COLM-01 | `uv run python -m coleta --destino ./dados --data 2026-11-27` cria as chaves em `./dados/raw/...`, com o corpo original de cada fonte. | OP | SPEC-coleta-modo-local | `coleta/__main__.py`, `coleta/local.py` | `tests/unit/test_main.py::test_destino_grava_no_layout_do_bucket_sem_s3` | atendido | |
| COLM-02 | Duas execuções no mesmo `--destino` e na mesma data deixam os mesmos arquivos, e a segunda não faz requisição de rede. | OP | SPEC-coleta-modo-local | `coleta/__main__.py` | `tests/unit/test_main.py::test_destino_segunda_execucao_nao_busca_nada` | atendido | |
| COLM-03 | Com `--destino`, o comando roda sem nenhuma variável `S3_*` definida. | OP | SPEC-coleta-modo-local | `coleta/__main__.py` | `tests/unit/test_main.py::test_destino_grava_no_layout_do_bucket_sem_s3` | atendido | |
| COLM-04 | Sem `--destino`, o comando exige as variáveis `S3_*` e sai com código 2 se faltarem. | OP | SPEC-coleta-modo-local | `coleta/config.py`, `coleta/__main__.py` | `tests/unit/test_main.py::test_sem_variaveis_s3_sai_com_codigo_2`; `tests/unit/test_config.py::test_variavel_ausente_gera_erro_com_o_nome` | atendido | |
| COLM-05 | Falha em uma fonte não impede as outras, e o código de saída é `1`. | OP | SPEC-coleta-modo-local | `coleta/__main__.py` | `tests/unit/test_main.py::test_destino_falha_em_uma_fonte_retorna_1` | atendido | |
| COLM-06 | Os testes unitários do modo local não usam S3 nem rede. | OP | SPEC-coleta-modo-local | `tests/unit/test_main.py`, `tests/unit/test_local.py` | `tests/unit/test_local.py::test_nao_deixa_arquivo_temporario` | parcial | Mesma razão de COL-08: a ausência de rede é garantida pelo desenho dos testes, sem execução com a rede desligada registrada. |
| COLM-07 | A pasta `dados/` fica no `.gitignore`, e nenhum arquivo dela é versionado. | OP | SPEC-coleta-modo-local | `.gitignore` (linha `dados/`) | Registro: `.gitignore` contém `dados/`, `dados_silver/`, `dados_gold/` e `dados_carteira/`. | atendido | Evidência registrada, não executável. |
| COLM-08 | O workflow do GitHub Actions continua usando S3 e não passa `--destino`. | OP | ADR-002 | `.github/workflows/coleta.yml` (`uv run python -m coleta`, sem `--destino`) | Registro: revisão do workflow. | atendido | Evidência registrada, não executável. |

## Grupos da coleta (`specs/SPEC-coleta-grupos.md`)

| ID | Requisito | Objetivo | Decisão | Componente | Evidência | Estado | Razão |
|---|---|---|---|---|---|---|---|
| COLG-01 | Uma execução com sucesso grava os cinco objetos de `D`. | OP | SPEC-coleta-grupos | `coleta/__main__.py`, `coleta/keys.py` | `tests/unit/test_keys.py::test_chaves_do_dia_tem_as_cinco_fontes`; `tests/integration/test_coleta_real.py::test_chaves_do_dia_seguem_o_contrato` | atendido | O nome `test_primeira_execucao_grava_as_quatro_chaves` é anterior à inclusão do grupo. A asserção atual cobre as cinco. |
| COLG-02 | A segunda execução no mesmo dia não consulta nenhuma das fontes, incluindo o endpoint de grupos. | OP | SPEC-coleta-grupos | `coleta/__main__.py` | `tests/unit/test_main.py::test_segunda_execucao_no_mesmo_dia_nao_busca_nada` | atendido | |
| COLG-03 | Uma falha só no endpoint de grupos não impede as outras quatro chaves, e o código de saída é `1`. | OP | SPEC-coleta-grupos | `coleta/__main__.py` | `tests/unit/test_main.py::test_falha_em_uma_fonte_nao_para_as_outras` | parcial | O teste é genérico por fonte. Não há teste que falhe especificamente o endpoint de grupos. |
| COLG-04 | Os quatro objetos existentes continuam com o mesmo nome, formato e conteúdo. | OP | SPEC-coleta-grupos | `coleta/local.py`, `coleta/storage.py` | `tests/unit/test_local.py::test_segunda_gravacao_nao_sobrescreve` | parcial | Não há teste que compare os quatro objetos antes e depois da inclusão do grupo. |
| COLG-05 | O objeto `groups.json` contém o grupo `23237` com `name`, `abbreviation` e `publishedOn`. | P1 | SPEC-silver, fonte da `colecao` | `coleta/tcgcsv.py`, `silver/transformar.py` | `tests/unit/test_transformar.py::test_colecao_vem_do_grupos_com_contrato`; `tests/unit/test_tcgcsv.py::test_grupos_devolve_corpo_original` | atendido | |

## Silver (`specs/SPEC-silver.md`)

| ID | Requisito | Objetivo | Decisão | Componente | Evidência | Estado | Razão |
|---|---|---|---|---|---|---|---|
| SIL-01 | `uv run python -m silver --origem ./dados --destino ./dados_silver` gera as cinco tabelas com as colunas mínimas, nomes e tipos do contrato. | P1–P5 | ADR-003 | `silver/escrita.py`, `silver/modelos.py`, `silver/__main__.py` | `tests/unit/test_escrita.py::test_schemas_tem_os_tipos_do_contrato`; `tests/unit/test_silver_main.py::test_reconstroi_as_cinco_tabelas_a_partir_de_pasta_local` | atendido | |
| SIL-02 | Duas execuções seguidas geram arquivos idênticos. | OP | ADR-003 | `silver/escrita.py` | `tests/unit/test_escrita.py::test_mesma_entrada_gera_bytes_identicos`; `tests/unit/test_silver_main.py::test_duas_execucoes_geram_arquivos_identicos`; `tests/integration/test_silver_real.py::test_reconstroi_com_dados_reais_e_e_idempotente` | atendido | |
| SIL-03 | Um `market_price` nulo no raw aparece como nulo na silver, e não entra em média nem em variação. | P1, P2 | ADR-003 | `silver/transformar.py`, `dashboard/perguntas.py` | `tests/unit/test_transformar.py::test_precos_mantem_nulo_como_nulo`; `tests/unit/test_escrita.py::test_nulo_continua_nulo_no_parquet`; `tests/unit/test_dashboard_perguntas.py::test_pergunta1_preco_ausente_nao_vira_zero` | atendido | |
| SIL-04 | `cambio_diario` tem uma linha por dia útil com `Fechamento PTAX`, e nenhuma linha em 10/10, 11/10 ou 12/10 quando não houve boletim. | P3 | ADR-003 | `silver/transformar.py` | `tests/unit/test_transformar.py::test_cambio_sabado_nao_gera_linha`; `tests/unit/test_transformar.py::test_cambio_aceita_so_fechamento_e_um_por_dia`; `tests/integration/test_silver_real.py::test_cambio_real_nao_tem_linha_em_fim_de_semana` | parcial | 10/10 e 11/10 são sábado e domingo, cobertos. O 12/10 é feriado, e não há teste específico para ele. |
| SIL-05 | `cdi_diario` tem uma linha por dia, sem duplicatas, e a taxa de cada dia é a da primeira publicação. | P2 | ADR-003 | `silver/transformar.py` | `tests/unit/test_transformar.py::test_cdi_mantem_a_primeira_publicacao_e_registra_divergencia`; `tests/unit/test_transformar.py::test_cdi_da_janela_real_gera_um_registro_por_dia` | atendido | |
| SIL-06 | Registro inválido aparece na quarentena com o motivo, e a contagem por tabela aparece no log. | OP | ADR-003 | `silver/quarentena.py`, `silver/__main__.py` | `tests/unit/test_silver_main.py::test_rejeicao_vai_para_quarentena_com_motivo`; `tests/unit/test_transformar.py::test_produto_sem_classificacao_vai_para_quarentena` | parcial | A quarentena com motivo é testada. A linha de contagem no log não tem teste. |
| SIL-07 | A silver contém só dados que existem no raw. Nenhum dia é preenchido sem fonte. | P3 | ADR-003 | `silver/transformar.py` | `tests/unit/test_transformar.py::test_cambio_sabado_nao_gera_linha` | parcial | A regra é verificada para o câmbio. Não há teste que cubra todas as tabelas. |
| SIL-08 | O workflow roda a silver depois da coleta, sem alterar o que já funciona. | OP | ADR-002 | `.github/workflows/coleta.yml` (passo `silver`, com `if: always()`) | Registro: revisão do workflow. A execução automática está pendente (21h UTC de 28/11). | parcial | Falta observar a execução real no GitHub Actions. |

## Gold (`specs/SPEC-gold.md`)

| ID | Requisito | Objetivo | Decisão | Componente | Evidência | Estado | Razão |
|---|---|---|---|---|---|---|---|
| GOL-01 | `uv run python -m gold --origem ./dados_silver --destino ./dados_gold` gera as seis tabelas com os tipos definidos. | P1–P5 | ADR-004 | `gold/consultas.py`, `gold/escrita.py`, `gold/__main__.py` | `tests/unit/test_gold_main.py::test_gera_as_seis_tabelas_com_schema_fixo` | atendido | |
| GOL-02 | Duas execuções seguidas geram arquivos idênticos. | OP | ADR-004 | `gold/escrita.py` | `tests/unit/test_gold_main.py::test_duas_execucoes_geram_arquivos_identicos`; `tests/integration/test_gold_real.py::test_gold_a_partir_da_silver_real_e_idempotente` | atendido | |
| GOL-03 | Para um preço de 09/10 a 13/10, o valor em reais usa a PTAX de 09/10 e `data_ptax` registra 2026-10-09. | P1, P2 | ADR-004 (`ASOF JOIN`, cotação do dia ou anterior) | `gold/consultas.py` | `tests/unit/test_gold_consultas.py::test_semana_09_a_13_usa_a_cotacao_do_dia_ou_a_anterior`; `tests/unit/test_gold_consultas.py::test_cotacao_nunca_vem_do_futuro` | atendido | |
| GOL-04 | Um `market_price` nulo aparece nulo em `market_price_brl`. | P1 | ADR-004 | `gold/consultas.py` | `tests/unit/test_gold_consultas.py::test_nulo_em_usd_resulta_em_nulo_em_reais` | atendido | |
| GOL-05 | `dim_colecao` tem `serie = Scarlet & Violet` para a 151, e `dim_produto` tem a categoria do selado preenchida para todo selado. | P4 | ADR-004 | `gold/consultas.py` | `tests/unit/test_gold_consultas.py::test_serie_pelo_prefixo_do_nome`; `tests/unit/test_gold_consultas.py::test_categoria_do_selado` | atendido | |
| GOL-06 | A decomposição cambial fecha dentro de 1e-9 para todos os produtos com preço nos dois dias. | P1 | ADR-004 | `gold/consultas.py` | `tests/unit/test_gold_consultas.py::test_decomposicao_cambial_fecha` | atendido | |
| GOL-07 | A gold lê a silver de todas as coleções, e aparece no log quantas coleções entraram. | P3 | ADR-004 | `gold/entrada.py`, `gold/__main__.py` | `tests/unit/test_gold_entrada.py::test_aceita_silver_de_varias_colecoes` | parcial | A leitura de várias coleções é testada. A linha de contagem no log não tem teste. |

## Carteiras do desafio (`specs/SPEC-carteira.md`)

| ID | Requisito | Objetivo | Decisão | Componente | Evidência | Estado | Razão |
|---|---|---|---|---|---|---|---|
| CAR-01 | `uv run python -m carteira --origem ./dados_gold --destino ./dados_carteira` gera uma linha por carteira por dia, com as colunas do contrato. | DES | ADR-005 | `carteira/__main__.py`, `carteira/escrita.py` | `tests/unit/test_carteira_main.py::test_grava_o_contrato_com_uma_linha_por_carteira_por_dia_e_taxa`; `tests/integration/test_carteira_real.py::test_carteira_real_tem_uma_linha_por_carteira_por_dia_e_taxa` | atendido | |
| CAR-02 | A composição de cada carteira não muda ao acrescentar dias posteriores. | DES | ADR-005, composição só com dados do primeiro dia | `carteira/montagem.py` | `tests/unit/test_carteira_montagem.py::test_acrescentar_precos_de_outro_dia_nao_muda_a_montagem` | atendido | |
| CAR-03 | A carteira `PPP` compra exatamente Psyduck, Poliwhirl e Pikachu IR, 1 unidade cada, com total de R$ 718,26 pela PTAX de 27/11. | DES | ADR-005 (`PPP`, a pedido do aluno) | `carteira/montagem.py` | `tests/unit/test_carteira_montagem.py::test_ppp_compra_as_tres_ilustracoes_uma_unidade_cada`; `tests/integration/test_carteira_real.py::test_ppp_do_primeiro_dia_bate_com_as_cartas_reais` | atendido | |
| CAR-04 | A carteira `selado` compra 1 Booster Bundle. | DES | ADR-005 (confirmado pelo aluno) | `carteira/montagem.py` | `tests/unit/test_carteira_montagem.py::test_selado_escolhe_o_maior_preco_que_cabe_em_unidades_inteiras` | atendido | |
| CAR-05 | A carteira `cdi` não rende em sábado, domingo ou feriado. | DES | ADR-006 (rendimento só em dia útil) | `carteira/avaliacao.py` | `tests/unit/test_carteira_avaliacao.py::test_caixa_nao_rende_em_sabado_e_domingo`; `tests/unit/test_carteira_main.py::test_cdi_rende_so_em_dia_util` | parcial | Sábado e domingo são cobertos. Não há teste para feriado. |
| CAR-06 | As quatro métricas são calculadas para as cinco carteiras. | DES | ADR-006 | `carteira/metricas.py`, `carteira/montagem.py` | `tests/unit/test_carteira_metricas.py::test_retorno_acumulado_e_excesso_sobre_cdi`; `tests/unit/test_carteira_metricas.py::test_perda_maxima_de_uma_queda_conhecida`; `tests/unit/test_carteira_metricas.py::test_dias_com_preco_carregado_sao_acumulados`; `tests/unit/test_carteira_montagem.py::test_todas_as_cinco_carteiras_existem` | atendido | |
| CAR-07 | Duas execuções seguidas geram arquivos idênticos. | OP | ADR-006 | `carteira/escrita.py` | `tests/integration/test_carteira_real.py::test_duas_execucoes_geram_arquivos_identicos` | atendido | Coberto só na integração, com os dados reais. |

## Dashboard (`specs/SPEC-dashboard.md`)

| ID | Requisito | Objetivo | Decisão | Componente | Evidência | Estado | Razão |
|---|---|---|---|---|---|---|---|
| DAS-01 | `uv run streamlit run dashboard/app.py` abre sem erro com os dados locais. | P1–P5 | ADR-007 | `dashboard/app.py` | `tests/unit/test_dashboard_app.py::test_sem_dados_mostra_as_secoes_com_mensagem_e_nao_quebra`; `tests/integration/test_dashboard_real.py::test_app_abre_sem_erro_com_dados_locais` | atendido | |
| DAS-02 | As cinco perguntas e o placar mostram dados, ou a mensagem de dados insuficientes. | P1–P5, DES | ADR-007 | `dashboard/app.py` | `tests/unit/test_dashboard_app.py::test_sem_dados_mostra_as_secoes_com_mensagem_e_nao_quebra`; `tests/integration/test_dashboard_real.py::test_app_abre_sem_erro_com_dados_locais` | atendido | |
| DAS-03 | A decomposição da pergunta 1 fecha dentro de 1e-9 para cada carta. | P1 | ADR-007 | `dashboard/perguntas.py` | `tests/unit/test_dashboard_perguntas.py::test_pergunta1_decomposicao_fecha_e_respeita_minimo_em_dolar` | atendido | |
| DAS-04 | Na pergunta 3, o índice de cada coleção é 100 no primeiro dia. | P3 | ADR-007 | `dashboard/perguntas.py` | `tests/unit/test_dashboard_perguntas.py::test_pergunta3_cada_colecao_comeca_em_100_e_inclui_ptax` | atendido | |
| DAS-05 | Na pergunta 4, o número de cartas que somam 80% é calculado sobre o valor do último dia. | P4 | ADR-007 | `dashboard/perguntas.py` | `tests/unit/test_dashboard_perguntas.py::test_pergunta4_participacao_soma_100_e_cartas_80` | atendido | |
| DAS-06 | Na pergunta 5, só entram cartas com pelo menos US$ 5 no primeiro dia. | P5 | ADR-007 | `dashboard/perguntas.py` | `tests/unit/test_dashboard_perguntas.py::test_pergunta5_usa_so_cartas_de_pelo_menos_5_dolares_e_tres_dias` | atendido | |
| DAS-07 | Cartas com `Code Card` não aparecem nas perguntas 1, 3 e 4. | P1, P3, P4 | ADR-007 | `dashboard/perguntas.py` | `tests/unit/test_dashboard_perguntas.py::test_pergunta1_decomposicao_fecha_e_respeita_minimo_em_dolar` | parcial | A exclusão é testada na pergunta 1. Não há teste nas perguntas 3 e 4. |
| DAS-08 | Todo valor em reais traz a data e a unidade. | P1–P5 | ADR-007 | `dashboard/graficos.py`, `dashboard/app.py` | `tests/unit/test_dashboard_graficos.py::test_tabela_variacoes_arredonda_precos_e_traz_link_e_imagem` | parcial | Os nomes das colunas trazem `(R$)`, mas a data e a legenda são verificadas só por revisão visual. |

## Observabilidade (`specs/SPEC-observabilidade.md`)

| ID | Requisito | Objetivo | Decisão | Componente | Evidência | Estado | Razão |
|---|---|---|---|---|---|---|---|
| OBS-C1 | Uma execução do workflow aparece no Datadog com status, duração e métricas de dados. | OP | ADR-008 | `observabilidade/execucao.py`, `.github/workflows/coleta.yml` | Registro: execução local da silver com `env:dev` aparece no Datadog com evento, duração e métricas (28/11). | parcial | Falta a execução no GitHub Actions (`env:prod`), agendada para 21h UTC de 28/11. |
| OBS-C2 | Forçar uma falha em uma etapa gera evento com `resultado=falha` e dispara o monitor. | OP | ADR-008 | `observabilidade/execucao.py`, `observabilidade/definicoes/monitores.json` | `tests/unit/test_observabilidade_execucao.py::test_excecao_envia_falha_e_relanca` | parcial | O evento de falha é testado. O disparo do monitor não foi observado. |
| OBS-C3 | Sem `DD_API_KEY`, o pipeline roda sem erro e sem envio. | OP | ADR-008 | `observabilidade/config.py`, `observabilidade/execucao.py` | `tests/unit/test_observabilidade_config.py::test_sem_chave_fica_desligado`; `tests/unit/test_observabilidade_execucao.py::test_sem_config_nao_envia_nada` | atendido | |
| OBS-C4 | Os testes cobrem envio, desativação e falha, com cobertura ≥ 80% no módulo. | OP | ADR-008 | `observabilidade/` | `tests/unit/test_observabilidade_envio.py::test_falha_nao_levanta_excecao`; medição registrada em 28/11: cada módulo acima de 80%, total 95%. | atendido | |
| RF1 | Cada etapa envia um evento de execução ao final, com `resultado`, `etapa`, `duracao_s` e `data_referencia`. | OP | ADR-008 | `observabilidade/execucao.py` | `tests/unit/test_observabilidade_execucao.py::test_sucesso_envia_evento_ok_com_duracao_e_data` | atendido | |
| RF2 | Cada etapa envia métricas de dados com o prefixo `colecao151.`, tagueadas por `etapa` e `group_id`. | OP | ADR-008 | `observabilidade/execucao.py` | `tests/unit/test_observabilidade_execucao.py::test_metricas_saem_com_tags_da_etapa_e_data` | atendido | |
| RF3 | Os logs seguem o nível e a mensagem, em JSON, com `service`, `etapa` e `execucao_id`. | OP | ADR-008 | `observabilidade/logs.py` | `tests/unit/test_observabilidade_logs.py::test_saida_e_json_com_campos_da_spec` | atendido | |
| RF4 | Falha no envio não interrompe o pipeline. | OP | ADR-008 | `observabilidade/envio.py` | `tests/unit/test_observabilidade_envio.py::test_falha_nao_levanta_excecao`; `tests/unit/test_observabilidade_envio.py::test_tenta_de_novo_em_erro_de_rede_e_depois_desiste` | atendido | |
| RF5 | A chave `DD_API_KEY` e o site `DD_SITE` vêm dos secrets do GitHub. Nenhuma chave é gravada no repositório. | OP | ADR-008 | `.github/workflows/coleta.yml`, `observabilidade/config.py` | Registro: revisão do workflow e varredura de todos os arquivos do projeto sem encontrar as chaves (28/11). | atendido | Evidência registrada, não executável. |
| RF6 | Sem `DD_API_KEY`, a observabilidade fica desligada e o pipeline roda igual. | OP | ADR-008 | `observabilidade/config.py` | `tests/unit/test_observabilidade_config.py::test_sem_chave_fica_desligado` | atendido | |
| RF7 | Os passos de envio são `if: always()`. | OP | ADR-008 | `.github/workflows/coleta.yml` | Registro: revisão do workflow. A execução com falha simulada está pendente. | parcial | Falta observar uma execução com falha. |
| RF8 | Toda execução tem `env:dev` ou `env:prod`, pela detecção de `GITHUB_ACTIONS=true`. | OP | ADR-008, decisão 11 | `observabilidade/contexto.py` | `tests/unit/test_observabilidade_contexto.py::test_local_e_env_dev_com_origem_local`; `tests/unit/test_observabilidade_contexto.py::test_action_e_env_prod_com_commit_branch_e_run` | atendido | |
| RF9 | Eventos, logs e métricas trazem `origem`, e na Action também `commit`, `branch`, `run_id` e `workflow`. | OP | ADR-008, decisão 12 | `observabilidade/contexto.py`, `observabilidade/logs.py`, `observabilidade/execucao.py` | `tests/unit/test_observabilidade_contexto.py::test_evento_e_metricas_levam_env_prod_na_action`; `tests/unit/test_observabilidade_contexto.py::test_logs_saem_com_env_e_ddtags` | atendido | |
| RF10 | Cada etapa envia `duracao_s` e `execucao`, com a tag `resultado`. | OP | ADR-008, decisão 13 | `observabilidade/execucao.py` | `tests/unit/test_observabilidade_contexto.py::test_envia_duracao_e_contagem_de_execucao_com_resultado` | atendido | |
| RF11 | Um único dashboard, com filtro de ambiente (padrão `prod`), agrupando execução, etapas, logs de erro e o status dos monitores. | OP | ADR-008, decisão 14 | `observabilidade/definicoes/dashboard.json`, `observabilidade/painel.py` | `tests/unit/test_observabilidade_painel.py::test_definicoes_versionadas_sao_json_valido`; registro: dashboard criado e atualizado pela API (28/11). | parcial | A criação pela API é registrada. A conferência visual do dashboard pelo aluno está pendente. |
| RF12 | Os monitores avaliam só `env:prod`. | OP | ADR-008, decisão 15 | `observabilidade/definicoes/monitores.json` | `tests/unit/test_observabilidade_painel.py::test_todo_monitor_avalia_so_producao` | atendido | |

## Requisitos sem evidência

Nenhum. Todas as linhas têm ao menos uma evidência, e as linhas `parcial` dizem o que falta.

## Componentes que nenhum requisito cita

Estes componentes têm código e testes, mas nenhuma linha da matriz os cita. Pelo critério do material, o código sem requisito que o justifique é lacuna de especificação. Ação pendente: ou o requisito entra na spec do módulo, ou o componente sai do código.

- `carteira/calculo.py`: orquestra a montagem e as métricas da carteira. Os testes são os de `carteira/montagem.py` e `carteira/metricas.py`.
- `dashboard/dados.py`: leitura da gold e das carteiras. Coberto por `tests/unit/test_dashboard_dados.py`, sem linha na matriz.
- `gold/conexao.py`: conexão DuckDB com httpfs para o bucket. Coberto por `tests/unit/test_gold_conexao.py`, sem linha na matriz.
- `silver/leitura.py`: leitura do raw, local ou no bucket. Sem teste próprio; é exercitado pelos testes de `silver/__main__.py`.

## Testes que não citam requisito

Estes testes existem e passam, mas não aparecem em nenhuma linha da matriz. Ou verificam um contrato interno de apoio aos requisitos (a maioria), ou são candidatos a virar evidência de um critério. Os nomes abaixo são os da coleta do pytest.

**tests/integration/test_carteira_real.py** (1)

`test_cesta_no_primeiro_dia_nao_tem_dias_carregados`

**tests/integration/test_coleta_real.py** (4)

`test_cdi_janela_traz_taxas_diarias`, `test_ptax_dia_util_tem_boletim_de_fechamento`, `test_tcgcsv_precos_tem_o_contrato_esperado`, `test_tcgcsv_produtos_tem_o_contrato_esperado`

**tests/integration/test_dashboard_real.py** (3)

`test_concentracao_da_colecao_principal_soma_100_por_cento`, `test_le_as_colecoes_e_os_produtos_reais`, `test_placar_sem_carteiras_nao_quebra`

**tests/integration/test_gold_real.py** (1)

`test_httpfs_le_a_silver_no_endpoint_da_turma`

**tests/integration/test_silver_real.py** (1)

`test_produto_real_so_tem_cartas_e_selados`

**tests/unit/test_bcb.py** (3)

`test_data_cdi_usa_dia_mes_ano`, `test_data_ptax_usa_mes_dia_ano`, `test_ptax_dia_util_devolve_corpo_original`

**tests/unit/test_carteira_avaliacao.py** (7)

`test_cambio_de_fim_de_semana_usa_a_ultima_ptax`, `test_carta_vale_com_taxa_de_venda_e_compra_do_dia`, `test_cdi_avalia_so_o_caixa_com_taxa`, `test_dolar_vale_a_ptax_de_compra_do_dia`, `test_juros_compostos_do_cdi`, `test_preco_ausente_usa_o_ultimo_observado_e_marca_o_dia`, `test_taxa_de_venda_zero_remove_o_desconto`

**tests/unit/test_carteira_entrada.py** (1)

`test_produto_de_outra_colecao_nao_entra_como_se_fosse_da_151`

**tests/unit/test_carteira_main.py** (2)

`test_ppp_no_primeiro_dia_desconta_a_taxa_de_venda`, `test_sem_origem_e_sem_s3_sai_com_codigo_2`

**tests/unit/test_carteira_metricas.py** (2)

`test_perda_maxima_nao_diminui_quando_o_valor_recupera`, `test_primeiro_dia_sem_queda_tem_perda_zero`

**tests/unit/test_carteira_montagem.py** (6)

`test_cdi_comeca_todo_em_caixa`, `test_cesta_compra_quando_a_carta_cabe_nos_cem_reais`, `test_cesta_so_compra_cartas_que_cabem_nos_cem_reais`, `test_dolar_converte_pela_venda_do_primeiro_dia`, `test_ppp_sem_preco_no_primeiro_dia_falha_alto`, `test_selado_nao_escolhe_o_que_nao_cabe`

**tests/unit/test_config.py** (2)

`test_carrega_todas_as_variaveis`, `test_variavel_vazia_conta_como_ausente`

**tests/unit/test_dashboard_dados.py** (4)

`test_le_carteiras_de_todos_os_alunos`, `test_le_gold_de_todas_as_colecoes`, `test_produto_nao_herda_grupo_do_caminho`, `test_sem_carteiras_devolve_lista_vazia`

**tests/unit/test_dashboard_graficos.py** (7)

`test_barras_raridade_usa_valor_e_nome_da_colecao`, `test_dispersao_risco_tem_retorno_e_volatilidade`, `test_linhas_colecoes_empilha_cada_colecao`, `test_linhas_indices_intercala_as_duas_series_por_dia`, `test_tabela_concentracao_traz_cartas_e_total`, `test_tabela_placar_arredonda_valor_e_mantem_metricas`, `test_tabela_variacoes_vazia_mantem_colunas_e_nao_quebra`

**tests/unit/test_dashboard_perguntas.py** (5)

`test_pergunta1_sem_dois_dias_fica_vazia`, `test_pergunta1_separa_altas_de_quedas`, `test_pergunta2_indices_comecam_em_100`, `test_placar_aponta_a_carteira_de_menor_perda`, `test_placar_compara_selado_com_cdi_e_cesta_com_dolar`

**tests/unit/test_escrita.py** (4)

`test_cambio_e_cdi_tem_schema_do_contrato`, `test_colecao_grava_no_caminho_do_contrato_e_le_de_volta`, `test_preco_diario_particiona_por_dia`, `test_tabela_vazia_mantem_o_schema`

**tests/unit/test_gold_conexao.py** (3)

`test_com_http_desliga_ssl`, `test_com_https_configura_s3_com_ssl`, `test_sem_config_devolve_conexao_local_sem_extensao`

**tests/unit/test_gold_consultas.py** (3)

`test_acabamentos_distintos`, `test_cdi_zero_em_dia_sem_taxa`, `test_dia_da_semana_e_calendario_continuo`

**tests/unit/test_gold_entrada.py** (4)

`test_arquivo_com_schema_errado_fica_de_fora_e_aparece_no_log`, `test_colunas_extras_do_contrato_sao_aceitas`, `test_esquema_de_referencia_vem_da_silver`, `test_quarentena_da_silver_e_ignorada`

**tests/unit/test_gold_main.py** (3)

`test_arquivo_com_schema_errado_nao_derruba_a_gold`, `test_fato_preco_gravado_com_valores_em_reais`, `test_sem_origem_e_sem_s3_sai_com_codigo_2`

**tests/unit/test_http.py** (4)

`test_4xx_nao_e_repetido`, `test_5xx_depois_de_tres_tentativas_levanta_erro`, `test_5xx_e_repetido_com_espera_exponencial`, `test_erro_de_rede_e_repetido`

**tests/unit/test_keys.py** (4)

`test_chave_raw_segue_o_contrato_da_turma`, `test_data_do_job_no_horario_de_coleta`, `test_data_do_job_usa_brasilia_e_nao_utc`, `test_group_id_da_colecao_151`

**tests/unit/test_local.py** (2)

`test_caminho_usa_as_pastas_da_chave`, `test_existe_falso_antes_da_gravacao`

**tests/unit/test_main.py** (1)

`test_data_invalida_e_rejeitada_pelo_argparse`

**tests/unit/test_modelos.py** (8)

`test_amostra_real_gera_22_selados_e_19_fora`, `test_cambio_so_aceita_fechamento_ptax`, `test_cdi_converte_taxa_e_rejeita_texto_invalido`, `test_classificacao_de_produto`, `test_colecao_aceita_dados_validos`, `test_nenhum_acessorio_entra_como_selado`, `test_preco_aceita_nulo_e_rejeita_texto`, `test_produto_rejeita_tipo_fora_do_contrato`

**tests/unit/test_observabilidade_config.py** (4)

`test_chave_vazia_fica_desligado`, `test_com_chave_usa_site_padrao_us1`, `test_le_do_ambiente_do_processo`, `test_site_informado_e_respeitado`

**tests/unit/test_observabilidade_contexto.py** (1)

`test_config_carrega_o_contexto_do_ambiente`

**tests/unit/test_observabilidade_envio.py** (4)

`test_envia_logs_com_chave_no_cabecalho`, `test_envia_metricas_no_endpoint_de_series`, `test_nao_repete_em_erro_do_cliente`, `test_repete_em_5xx_e_sucede_na_segunda`

**tests/unit/test_observabilidade_execucao.py** (2)

`test_codigo_de_saida_diferente_de_zero_vira_falha`, `test_logs_da_etapa_vao_junto_com_o_evento`

**tests/unit/test_observabilidade_logs.py** (3)

`test_coletor_guarda_os_registros`, `test_configurar_de_novo_nao_duplica_handlers`, `test_gera_execucao_id_quando_nao_informado`

**tests/unit/test_observabilidade_painel.py** (8)

`test_credenciais_exigem_as_duas_chaves`, `test_credenciais_usam_site_padrao`, `test_dashboard_existente_e_atualizado_pelo_id`, `test_dashboard_novo_e_criado`, `test_main_com_pasta_inexistente_sai_com_erro`, `test_main_sem_chaves_sai_com_erro`, `test_monitores_criam_ou_atualizam_e_marcam_o_projeto`, `test_recusa_da_api_vira_erro_claro`

**tests/unit/test_silver_main.py** (3)

`test_precos_de_acessorios_ficam_fora`, `test_reconstroi_a_partir_do_bucket_simulado`, `test_s3_sem_variaveis_sai_com_codigo_2`

**tests/unit/test_storage.py** (5)

`test_erro_diferente_de_ausente_propaga`, `test_existe_falso_para_chave_ausente`, `test_gravar_se_ausente_grava_corpo_original`, `test_nunca_apaga_objeto`, `test_segunda_gravacao_no_mesmo_dia_nao_sobrescreve`

**tests/unit/test_tcgcsv.py** (3)

`test_falha_persistente_levanta_erro`, `test_precos_devolve_corpo_original`, `test_urls_da_colecao_151`

**tests/unit/test_transformar.py** (6)

`test_cdi_com_valor_invalido_vai_para_quarentena`, `test_colecao_ausente_vai_para_quarentena`, `test_preco_sem_product_id_vai_para_quarentena`, `test_produto_usa_a_versao_mais_recente`, `test_produtos_da_amostra_real_mantem_cartas_e_selados`, `test_raw_com_estrutura_inesperada_nao_derruba_a_execucao`

