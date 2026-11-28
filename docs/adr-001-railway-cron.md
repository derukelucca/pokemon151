# ADR 001: Agendamento da coleta com cron de serviço do Railway

Status: superseded by ADR 002 (2026-11-28)

## Contexto

O coletor precisa rodar uma vez por dia, depois das 20h UTC, quando o TCGCSV atualiza os preços. A coleta é curta: três requisições ao TCGCSV, uma à PTAX e uma ao CDI, e depois o processo termina. O projeto precisa de um agendamento que não custe recurso entre execuções e que seja simples de operar.

As opções consideradas pelo documento da disciplina são Railway e GitHub Actions.

## Decisão

Usar **cron de serviço do Railway**. O serviço `coleta` roda `python -m coleta` com a expressão `0 21 * * *` no campo **Cron Schedule**.

- **Horário:** 21h UTC, equivalente a 18h em Brasília. Fica 1 hora depois da atualização do TCGCSV (20h UTC) e bem antes do fechamento do dia.
- **Data do job:** calculada em `America/Sao_Paulo` no momento da execução, então a execução das 18h de Brasília grava a chave do dia corrente.
- **Variáveis:** `S3_ENDPOINT`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`, `S3_REGION` e `S3_BUCKET` ficam em *Variables* do serviço, nunca no repositório.
- **Código de saída:** `0` se as quatro chaves estão no bucket, `1` se alguma fonte falhou, `2` se faltar variável de ambiente.

## Por que cron do Railway

- A coleta termina em poucos segundos. Um serviço sempre ligado (*worker*) gastaria recurso o dia todo para fazer uma tarefa diária.
- A configuração fica no mesmo lugar onde moram as variáveis do coletor.
- O histórico de execuções fica visível no painel (*Cron Runs*) e no CLI (`railway cron list`).

## Limites da plataforma que afetam o projeto

Verificados na documentação do Railway em 28/11/2026:

1. **Fuso UTC.** A expressão é interpretada em UTC. Por isso o horário está escrito como 21h UTC.
2. **Horário aproximado.** A execução pode começar alguns minutos depois do horário marcado. Não afeta a regra das 20h UTC.
3. **Execução anterior ativa bloqueia a seguinte.** Se o processo não terminar, a execução do dia seguinte é pulada. O código fecha o cliente HTTP ao final, e a exceção por fonte garante que o processo termina.
4. **Sem retry automático.** O Railway não repete uma execução que falhou. A repetição fica dentro do próprio processo: três tentativas com espera exponencial para erros de rede e 5xx. Uma falha que persistir vira lacuna no dia, registrada no log como `falhou`.
5. **Intervalo mínimo de 5 minutos.** O projeto usa uma execução por dia, muito acima desse limite.

## Consequências

- Uma lacuna na série acontece quando a execução de um dia falha de forma persistente. Ela deve ser explicada no README, conforme o documento da disciplina.
- A coleta de um dia passado **não é recuperável** pelo TCGCSV. O endpoint devolve só os preços atuais. Gravar preços com uma data anterior seria dado inventado. Por isso a coleta de preços só é válida para o dia em que roda. Ver a questão em aberto abaixo.
- Para verificar o agendamento, basta olhar o *Cron Runs* do serviço depois de cada dia.

## Alternativas consideradas

- **GitHub Actions com `schedule`:** funciona, mas o horário também é UTC, com atraso que pode passar de uma hora em horários de pico, e o acesso ao bucket exige segredos no repositório. Fica como plano B se o Railway deixar de estar disponível.
- **Worker sempre ligado com `schedule` em Python:** gasta recurso o dia todo e exige cuidado com reinício do processo.
- **Execução manual diária:** descartada, porque depende de lembrança e quebra a série.

## Decisão sobre `--data` com data passada

Não há trava no CLI. A regra fica documentada no README: `--data` não é usado para preencher datas passadas, e lacunas são explicadas na tabela do README.
