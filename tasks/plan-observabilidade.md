# Plano técnico: módulo `observabilidade`

Spec: `specs/SPEC-observabilidade.md` (approved 2026-11-28)
Status: proposed

## Componentes

| Arquivo | Papel | Depende de |
|---|---|---|
| `observabilidade/config.py` | Lê `DD_API_KEY` e `DD_SITE`; desliga tudo quando a chave não existe | — |
| `observabilidade/envio.py` | Envio HTTP com `urllib`: logs (`/api/v2/logs`), métricas (`/api/v2/series`) e eventos de execução; falha vira aviso | config |
| `observabilidade/execucao.py` | Context manager que mede a etapa, registra `status`, `duracao_s`, `data_referencia` e `execucao_id` | envio |
| `observabilidade/logs.py` | Formatter JSON para o `logging`, com `service`, `etapa` e `execucao_id` | — |
| `observabilidade/painel.py` | Script que cria ou atualiza o dashboard e os monitores pela API, com Application Key | config |
| `observabilidade/definicoes/` | JSON do dashboard e dos monitores, versionado | — |

Integração: `coleta`, `silver`, `gold` e `carteira` envolvem a execução com `execucao.py`. Nenhum módulo de dados muda a lógica.

## Ordem de implementação

1. **Config e desligamento:** sem `DD_API_KEY`, nada é enviado e nenhum erro é lançado.
2. **Envio com falha isolada:** timeout curto, retry de 3 tentativas, aviso no log em caso de erro.
3. **Logs JSON:** formatter com os campos da spec, ligado ao `basicConfig` de cada `__main__`.
4. **Execução:** evento por etapa, com duração e status, mesmo quando a etapa levanta exceção.
5. **Métricas de dados:** contagens de produtos, preços, quarentena, dias carregados e chegada de PTAX e CDI, após cada etapa.
6. **Workflow:** passos de envio com `DD_API_KEY` e `DD_SITE` vindos dos secrets, `if: always()`.
7. **Painel e monitores:** script de criação por API, com definições em JSON.
8. **Documentação:** ADR 008, README e medição da cobertura.

## Riscos e mitigação

| Risco | Mitigação |
|---|---|
| Vazamento da chave de API | Chave só em secret e variável local; teste que confere que o repositório não contém `DD_API_KEY` com valor. |
| Falha do Datadog derrubar a coleta | Envio isolado, com timeout e retry; testes de falha de rede. |
| Métricas com data errada | Usar a `data_referencia` da própria etapa, não a data de execução. |
| Application Key sem escrita | O script de painel verifica permissão antes de criar e informa o erro. |
| Monitor de "sem dados" disparar em dia de feriado ou falha de rede | Janela de 22h UTC; mensagem indica para conferir o Actions. |

## Checkpoints

- Após o passo 2: `python -m coleta` roda igual sem `DD_API_KEY`, e com a chave envia um evento de teste.
- Após o passo 4: uma execução local aparece no Datadog com status e duração.
- Após o passo 6: a execução manual do workflow gera eventos de todas as etapas.
- Após o passo 7: dashboard e monitores existem no Datadog e o monitor de falha dispara com um teste forçado.

## Fora deste plano

- APM e rastreamento distribuído.
- Biblioteca cliente do Datadog.
- Alertas de variação de preço.

## Diagrama C4 (componentes)

```mermaid
C4Component
  Container_Boundary(observabilidade, "observabilidade") {
    Component(config, "config", "Python", "Lê DD_API_KEY e DD_SITE; sem chave, fica desligada")
    Component(contexto, "contexto", "Python", "Define env:dev ou env:prod pela GITHUB_ACTIONS")
    Component(logs, "logs", "logging", "Logs JSON com nivel")
    Component(execucao, "execucao", "Python", "Envolve cada etapa: duração, resultado e métricas")
    Component(envio, "envio", "urllib", "Envia eventos, métricas e logs; falha não derruba o pipeline")
    Component(painel, "painel", "Python", "Cria ou atualiza o painel e os monitores pela API")
  }
  System_Ext(datadog, "Datadog US1", "API HTTP")
  Rel(execucao, config, "Lê")
  Rel(execucao, contexto, "Usa")
  Rel(execucao, logs, "Grava com")
  Rel(execucao, envio, "Envia com")
  Rel(envio, datadog, "POST", "HTTPS")
  Rel(painel, datadog, "Cria e atualiza", "HTTPS com DD_APP_KEY")
```
