# Spec: Observabilidade com Datadog (módulo `observabilidade`) — V1

Status: approved (2026-11-28), decisões das perguntas em aberto registradas abaixo
Módulo: `observabilidade` (novo, ver `specs/capability-map.md`)

## Objetivo

Acompanhar a coleta diária sem abrir o GitHub Actions: saber se cada etapa rodou, quanto tempo levou, quantos dados entraram e se algo ficou para trás. Os dados vão para o Datadog, com um dashboard e monitores de falha.

## Escopo

1. **Execuções do pipeline.** Cada etapa (coleta, silver, gold, carteira) envia resultado, duração e código de saída.
2. **Métricas de dados.** Quantidade de produtos e preços coletados, registros em quarentena, dias com preço carregado e se PTAX e CDI chegaram.
3. **Logs estruturados.** Os logs de cada etapa vão ao Datadog com nível, módulo e execução, em JSON.
4. **Dashboard e monitores.** Painel com as métricas acima e monitores para: etapa com falha, coleta sem dados do dia, quarentena acima de zero, PTAX ou CDI ausentes.

## Fora de escopo

- Rastreamento distribuído (APM/ddtrace).
- Biblioteca cliente do Datadog. O envio usa HTTP com a biblioteca padrão.
- Instalação do Datadog Agent. O pipeline roda no GitHub Actions, então não há agent.
- Criação de dashboards e monitores pelo MCP, que está em modo somente leitura nesta organização. Eles são criados na interface do Datadog, ou por API com chave, se você aprovar.

## Requisitos

- **RF1.** Cada etapa envia um evento de execução ao final, com `resultado` (`ok` ou `falha`), `etapa`, `duracao_s` e `data_referencia`. O campo não se chama `status` porque o Datadog reserva esse nome para o nível do log.
- **RF2.** Cada etapa envia métricas de dados com o prefixo `colecao151.`, tagueadas por `etapa` e `group_id`.
- **RF3.** Os logs seguem o nível e a mensagem já usados hoje, em formato JSON, com os campos `service`, `etapa` e `execucao_id`.
- **RF4.** Falha no envio ao Datadog não interrompe o pipeline. Vira aviso no log do Actions.
- **RF5.** A chave `DD_API_KEY` e o site `DD_SITE` vêm dos secrets do GitHub. Nenhuma chave é gravada no repositório.
- **RF6.** Quando `DD_API_KEY` não está definida, a observabilidade fica desligada e o pipeline roda igual.
- **RF7.** Os passos de envio são `if: always()`, para registrar também as execuções que falharam.

## Restrições

- Sem dependência nova. Envio por `urllib` da biblioteca padrão.
- Sem chave de API no código, no README ou no histórico.
- Não grava dado de preço com data errada. Métricas usam a mesma data de referência da silver e da gold.
- Idioma: português (Brasil) nos nomes de campos e na documentação.

## Critérios de aceite

- Uma execução do workflow aparece no Datadog com status, duração e métricas de dados.
- Forçar uma falha em uma etapa gera evento com `status=falha` e dispara o monitor.
- Sem `DD_API_KEY`, o pipeline roda sem erro e sem envio.
- Testes unitários cobrem o envio, a desativação e a falha de envio, com cobertura ≥ 80% no módulo.

## Revisão 2 (2026-11-28): ambiente, contexto e painel centralizado

Pedido do aluno, aprovado na mesma sessão.

- **RF8. Tag de ambiente.** Toda execução tem `env:dev` (máquina do aluno) ou `env:prod` (GitHub Actions). A detecção usa `GITHUB_ACTIONS=true`.
- **RF9. Contexto da execução.** Eventos, logs e métricas trazem `origem` (`local` ou `github-actions`). Na Action, também trazem `commit`, `branch`, `run_id` e `workflow`.
- **RF10. Métricas de execução.** Cada etapa envia `colecao151.duracao_s` e `colecao151.execucao` (1 por execução), com tag `resultado`.
- **RF11. Dashboard centralizado.** Um único dashboard, com variável de ambiente (padrão `prod`), agrupando execução, coleta, silver, gold, carteira, logs de erro e o status de todos os monitores do projeto.
- **RF12. Monitores filtrados por `env:prod`.** Execuções locais não disparam alerta.

## Decisões

1. **Dashboard e monitores por API.** Criados por script, com uma Application Key com escopo de escrita. A chave fica fora do repositório (variável de ambiente local). O MCP segue só para leitura.
2. **Site US1.** `DD_SITE=datadoghq.com`.
3. **Alerta de coleta sem dados às 22h UTC**, uma hora após a execução das 21h.
