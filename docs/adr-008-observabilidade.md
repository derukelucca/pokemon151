# ADR 008: Observabilidade com Datadog por API HTTP

Status: accepted (2026-11-28)
Spec: `specs/SPEC-observabilidade.md`
Plano: `tasks/plan-observabilidade.md`

## Decisões

1. **Envio por HTTP com a biblioteca padrão.** Logs vão para `http-intake.logs.<site>/api/v2/logs` e métricas para `api.<site>/api/v2/series`, por `urllib`. Não há biblioteca cliente nem dependência nova.
2. **Desligado sem chave.** Sem `DD_API_KEY`, `carregar_datadog` devolve `None` e nenhuma etapa envia nada. O pipeline roda igual, como antes.
3. **Falha de envio não derruba o pipeline.** Até três tentativas, com pausa curta. Erros de cliente (4xx, exceto 429) não são repetidos. Depois disso, o envio vira aviso no log e o código de saída da etapa não muda.
4. **Campo `resultado`, e não `status`, no evento de execução.** O Datadog reserva `status` para o nível do log. O nível dos logs é `nivel`, e o resultado da etapa é `resultado` (`ok` ou `falha`).
5. **Logs em JSON com `service`, `etapa` e `execucao_id`.** A mesma linha vai para a saída padrão, que o GitHub Actions mostra, e para o envio ao Datadog.
6. **Atributos customizados com `@` nas consultas.** Como `@evento`, `@etapa` e `@resultado` são atributos JSON do log, os monitores e o painel os consultam com o prefixo `@`.
7. **Métricas com data de referência em tag.** O timestamp é o momento do envio, porque o Datadog recusa pontos muito antigos. A data da etapa vai na tag `data:AAAA-MM-DD`.
8. **Painel e monitores por API, com script versionado.** `observabilidade/painel.py` lê `observabilidade/definicoes/*.json` e cria ou atualiza o dashboard e os monitores. A criação é idempotente: o script busca pelo título e pelo nome, e atualiza em vez de duplicar.
9. **Monitor de coleta do dia com agenda diária às 22h UTC.** O monitor usa agendamento customizado, para avaliar uma vez por dia e não a cada hora.
10. **Testes não enviam nada.** Uma fixture global remove `DD_API_KEY` e `DD_APP_KEY` do ambiente durante os testes.

## Revisão 2: ambiente e painel centralizado

11. **Ambiente pela origem da execução.** `GITHUB_ACTIONS=true` marca `env:prod` e `origem:github-actions`. Qualquer outra execução é `env:dev` e `origem:local`. Eventos, logs e métricas carregam a tag, e logs também trazem `ddtags`.
12. **Contexto da Action.** Commit (7 caracteres), branch, `run_id` e workflow aparecem no evento de execução. Ajuda a ligar um alerta ao commit que o causou.
13. **Métricas de execução.** `colecao151.duracao_s` e `colecao151.execucao`, por etapa e resultado, alimentam o painel de execução.
14. **Um dashboard, com grupos e filtro `env`.** O filtro padrão é `prod`. O widget de status reúne os monitores pela tag `projeto:colecao151`.
15. **Monitores só avaliam `prod`.** As queries têm `env:prod`, para que testes locais não disparem alerta.

Limitação: eventos enviados antes desta revisão não têm `env`, então não aparecem com o filtro ativo.

## Permissões

- O MCP do Datadog está em modo somente leitura nesta organização. Ele é usado para consultar dados, não para criar painel ou monitor.
- Dashboard e monitores são criados com uma Application Key pessoal, guardada numa variável de ambiente local. A chave não vai para o repositório nem para o histórico.
- O script não verifica permissão antes de escrever. Se a chave não tiver escopo de escrita, a primeira chamada de escrita volta com HTTP 403 e o script para com uma mensagem clara. Se o dashboard for criado e um monitor falhar, a execução seguinte atualiza o que já existe.

## Limitações conhecidas

- **Dados de teste no Datadog.** Antes da fixture da decisão 10, a suíte enviou alguns eventos de teste (etapas `coleta` e `gold` com resultados simulados). Eles têm data de referência 27/11 e ficam na retenção de logs até expirar. Não é possível apagá-los pela API de leitura.
- **Monitores de métrica dependem do primeiro envio.** Antes da primeira execução real com métricas, os monitores de quarentena, PTAX e CDI ficam sem dados.
- **Interpretação de dados em falta.** `notify_no_data` está desligado. Assim, a ausência total de dados não dispara alerta de métrica; a falta de coleta é coberta pelo monitor de agendamento das 22h.

## Alternativas consideradas

- **`ddtrace` e biblioteca cliente:** descartados, porque exigiriam dependência nova sem necessidade para logs e métricas simples.
- **Datadog Agent:** descartado, porque o pipeline roda no GitHub Actions, sem máquina própria.
- **Criar dashboard e monitores pela interface:** descartado pelo aluno, em favor de script versionado.
