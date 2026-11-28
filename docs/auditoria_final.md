# Autoauditoria final contra o enunciado

Data: 28/11/2026, 17h30 UTC. Commit auditado: `58afe3a` (branch `main`, último commit local). Commits não enviados: `24afca2`, `3ab8a44`, `2f756c6`, `2872964`, `58afe3a`. Nada foi corrigido nesta rodada; o relatório só aponta.

Legenda: **cumprido** = evidência verificada no repositório; **parcial** = existe, mas falta algo; **ausente** = não existe.

## Tabela dos 14 itens

| # | Item | Estado | Evidência | Lacuna |
|---|---|---|---|---|
| 1 | Artefatos SDD | parcial | Existem: `AGENTS.md`, `docs/00_persona.md`, `docs/01_objetivos_negocio.md`, `docs/atam.md`, `docs/rastreabilidade.md`, `docs/adr-001` a `adr-009`, C4 em `tasks/plan*.md`. Não existem: `specs/spec.md`, `specs/plan.md`, `specs/tasks.md`, `docs/prompts.md`, `docs/adr/`. | Os artefatos existem com outros nomes: uma spec por módulo em `specs/SPEC-*.md` e planos em `tasks/`. Não há `docs/prompts.md`. O C4 está em `tasks/plan*.md`, e não em `specs/plan.md`. Os critérios usam IDs próprios (COL-01, SIL-xx), não o formato Dado/Quando/Então. |
| 2 | Coleta | cumprido | `coleta/http.py:6` (`USER_AGENT = "colecao-151/1.0"`), `:7` (`PAUSA_SEGUNDOS = 0.1`), `:37` (repetição com espera crescente). Job diário em `.github/workflows/coleta.yml:5` (`cron: "0 21 * * *"`). | Nenhuma no código. A execução agendada ainda não rodou (ver limitadores). |
| 3 | Bruto | cumprido | Chave em `coleta/keys.py` (`raw/{fonte}/group_id=.../data=.../arquivo`). Existência antes de gravar: `coleta/storage.py:24` (`existe`) e `:34-36` (`gravar_se_ausente` devolve `JA_EXISTE` e não grava). Testes: `tests/unit/test_storage.py` e `tests/integration/test_storage_rustfs.py` (não sobrescreve num servidor S3 real). | Nenhuma. A integração com RustFS passou em 28/11. |
| 4 | Silver | parcial | Colunas e tipos fixos: `silver/escrita.py` (schemas pyarrow). Modelo Pydantic por tabela: `silver/modelos.py:35` (`ColecaoSilver`), `:43` (`ProdutoSilver`), `:54` (`PrecoSilver`), `:68` (`CambioSilver`), `:77` (`CdiSilver`). Quarentena com motivo: `silver/quarentena.py:10` (campo `motivo`). Preço ausente vira nulo: `silver/transformar.py:181-182` (`item.get("marketPrice")`). | Falta conferir o `DESCRIBE` da silver dos colegas com o contrato comum, antes da primeira gravação. Ver limitador "silver fora do contrato". |
| 5 | Gold | cumprido | `gold/consultas.py:6-13` (`ORDEM_GOLD`: dimensões de coleção, produto, data e acabamento, e fatos de câmbio e preço). Leitura da silver de todas as coleções: `gold/entrada.py`. Decisão: `docs/adr-004-gold.md`. | Nenhuma. |
| 6 | Reprocessamento | parcial | Evidência: `docs/evidencias/reprocessamento_2026-11-28.txt`, com 11 arquivos e os mesmos sha256 em duas execuções. O workflow roda dois comandos em sequência: `.github/workflows/coleta.yml:32` (`silver`) e `:34` (`gold`). | O material pede um comando único. Hoje são dois. Não há teste automatizado do reprocessamento (só a evidência manual). |
| 7 | Dashboard | cumprido | As cinco perguntas e o placar: `dashboard/app.py` (`secao_pergunta1` a `secao_pergunta5`, `secao_placar`, `secao_origem`). Imagem e link: `dashboard/graficos.py:18` (`imagem`) e `:27` (`link`). | Limitação conhecida, registrada como R-08 em `docs/atam.md`: a imagem fica numa coluna da tabela, e não ao passar o cursor. |
| 8 | Testes | parcial | Unitários sem rede: respx, moto e VCR. VCR para o TCGCSV: `tests/unit/test_tcgcsv_vcr.py` e `tests/cassettes/tcgcsv_colecao_151.yaml`. Container S3: `tests/integration/test_storage_rustfs.py` (RustFS, em vez de MinIO). | O material pede Testcontainers para o MinIO. A troca por RustFS está registrada em `docs/adr-009-testes-de-integracao.md`, mas continua sendo desvio. Falta a suíte rodar com a rede desligada. |
| 9 | Rastreabilidade | parcial | Matriz: `docs/rastreabilidade.md`. Commits: `git log --oneline` tem 0 commits com `T-xx` e 0 com `RF-`. | O formato `tipo(T-xx): descrição [RF-yy]` vale a partir do próximo commit. O histórico anterior não será reescrito. |
| 10 | Ordem SDD | parcial | Spec antes do código: carteira (`178eccd` antes de `afdcd65`). Spec no mesmo commit do código: coleta (`8775d93`), silver (`247e0d4`), gold (`66dd649`), dashboard (`f9d461b`). | Quatro módulos com spec e código no mesmo commit. Ver limitador "código sem especificação prévia". |
| 11 | Segredos | cumprido | `git ls-files` sem `.env`. Busca no histórico (`git log -p --all`) pelos padrões de chave do MinIO, `SECRET_KEY`, `ACCESS_KEY` e URLs com usuário e senha: 0 ocorrências. Busca nos arquivos do projeto por chaves no formato AWS e Datadog: 0 ocorrências. | Nenhuma. O arquivo `.coverage` estava versionado por engano. Foi removido do índice em `24afca2`, e não continha segredo. |
| 12 | Lacunas da série | cumprido | `README.md`, seção "Registro de lacunas": 27/11/2026 (coleta feita em 28/11 a partir do snapshot de 27/11 às 20h UTC) e CDI de 27/11. | Nenhuma. |
| 13 | Câmbio | cumprido | PTAX e CDI guardam `chave_raw`: `silver/transformar.py:187`, `:212`, `:233`. Conversão pelo último fechamento anterior ou igual: `gold/consultas.py:101` e `:131` (`ASOF`, com `d.data >= c.data`). Testes de fim de semana e feriado: `tests/unit/test_gold_consultas.py` (`test_feriado_sem_ptax_usa_a_cotacao_do_dia_util_anterior`), `tests/unit/test_carteira_avaliacao.py` (fim de semana e feriado do CDI e do câmbio). | Nenhuma. |
| 14 | Desafio | cumprido | Carteiras de R$ 1.000 (`carteira/montagem.py:5`, `CAPITAL_BRL`). Unidades inteiras (`:84`, `math.floor`). PPP com as cartas escolhidas (`:74`). Taxa de venda parametrizada (`carteira/avaliacao.py:7` e `:66`). Composição só com dados do primeiro dia (`carteira/montagem.py`). Contrato `gold_turma`: `carteira/escrita.py:21`. | Nenhuma. |

## Limitadores da seção 7.1 do enunciado

| Situação | Estado nesta auditoria |
|---|---|
| Pipeline que não roda a partir do README | **Pendente.** Clone limpo do commit `58afe3a` passou a suíte (211 testes) e o ruff. A coleta real depende de credenciais S3 e da execução das 21h UTC, que ainda não aconteceu. Não há execução do Actions registrada (`api.github.com/repos/derukelucca/pokemon151/actions/runs`: 0). |
| Segredo versionado | Não encontrado (item 11). |
| Silver fora do contrato comum na entrega | **Risco aberto.** Não foi feita a conferência do `DESCRIBE` com os colegas. Pelo critério do material, este é o limitador a fechar antes de 12/12. |
| Dia com dado inventado, ou escrita no prefixo de outra coleção | Não encontrado. O dia 27/11 está declarado como lacuna de horário. |
| Código sem especificação prévia | **Risco aberto.** Silver, gold, dashboard e coleta foram commitados junto com a spec (item 10). A carteira não tem o problema. |
| Aluno que não explica o projeto na mentoria | Depende da mentoria de 05/12. |

## Fato, lacuna e suposição

**Fatos verificados:** os itens 2, 3, 5, 7, 11, 12, 13 e 14. Os comandos e as linhas estão na tabela.

**Lacunas:** itens 1, 4, 6, 8, 9 e 10. Cada uma está descrita na tabela, com a ação correspondente.

**Suposições:**
- O formato Dado/Quando/Então foi tratado como exigência literal do enunciado. Se o professor aceitar IDs próprios com critérios verificáveis, o item 1 passa a parcial só por `specs/spec.md` e os nomes dos arquivos.
- O item 11 cobre os padrões de segredo que o enunciado lista. Uma chave com formato diferente não seria encontrada por essa busca.

## Próximas ações, por prioridade

1. Confirmar que a execução das 21h UTC roda, com os quatro passos e `env:prod` no Datadog (limitador 1).
2. Fazer a conferência do `DESCRIBE` da silver dos colegas com o contrato comum (limitador 3).
3. Registrar, para a mentoria, quais specs vieram junto com o código e por quê (limitador 5).
4. Criar `docs/prompts.md` com o histórico real dos prompts (item 1).
5. Reunir os commits novos com o formato `tipo(T-xx): descrição [RF-yy]` (item 9).
6. Unificar silver e gold em um comando, ou documentar a sequência como comando único (item 6).
