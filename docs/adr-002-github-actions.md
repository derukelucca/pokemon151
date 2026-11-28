# ADR 002: Agendamento da coleta com GitHub Actions

Status: accepted (2026-11-28)
Substitui: ADR 001 (cron de serviço do Railway)

## Contexto

O ADR 001 escolheu o cron de serviço do Railway. Depois, verificou-se que o GitHub Actions também atende ao projeto. Com um repositório público, o uso dos runners padrão é gratuito, e com um repositório privado o plano Free cobre cerca de 60 minutos de coleta por mês, bem abaixo do limite de 2.000 minutos.

## Decisão

Usar um workflow agendado do GitHub Actions, em `.github/workflows/coleta.yml`:

- **Agendamento:** `cron: "0 21 * * *"`, em UTC, ou seja, 18h em Brasília e depois da atualização do TCGCSV (20h UTC).
- **Execução manual:** `workflow_dispatch`, usado para testes e para a coleta do dia corrente, se necessário.
- **Concorrência:** grupo `coleta` sem cancelamento, para que duas execuções nunca gravem ao mesmo tempo.
- **Limite de tempo:** 15 minutos por execução.
- **Credenciais:** as cinco variáveis `S3_*` ficam em *Secrets* do repositório (**Settings** → **Secrets and variables** → **Actions**), nunca no arquivo do workflow.
- **Código de saída:** o mesmo do ADR 001. `0` se as quatro chaves estão no bucket, `1` se alguma fonte falhou, `2` se faltar variável.

## Consequências

- **Horário aproximado.** O GitHub pode atrasar execuções agendadas em horários de pico, e a execução pode até não acontecer. Se o atraso passar de 20h UTC, o preço gravado para o dia ainda é o da atualização do dia, mas a execução precisa acontecer. Por isso, uma falha de agendamento vira lacuna, a ser explicada no README.
- **Desativação por inatividade.** Em repositórios públicos, o GitHub desativa workflows agendados depois de 60 dias sem atividade. Um commit ocasional evita isso.
- **Monitoramento.** O histórico fica na aba **Actions** do repositório. Não há painel de cron, como no Railway.
- **Sem dependência de plataforma paga.** O custo fica dentro do limite gratuito em qualquer visibilidade do repositório.

## Alternativas consideradas

- **Cron de serviço do Railway (ADR 001):** mais previsível no horário e com painel de execuções. Descartado a pedido do aluno, para não depender de um serviço externo com créditos.
- **Worker sempre ligado:** descartado pelo mesmo motivo do ADR 001.
- **Execução manual diária:** descartada, porque quebra a série.

## Como reverter

Remover `.github/workflows/coleta.yml` e voltar a configurar o cron no Railway, conforme o ADR 001.
