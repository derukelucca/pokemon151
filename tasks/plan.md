# Plano técnico: módulo `coleta`

Spec: `specs/SPEC-coleta.md` (approved 2026-11-28)
Status: proposed

## Componentes

| Arquivo | Papel | Depende de |
|---|---|---|
| `coleta/config.py` | Lê `S3_*` do ambiente e define `GROUP_ID = 23237` | — |
| `coleta/keys.py` | Monta as quatro chaves de `raw/` para uma data | config |
| `coleta/http.py` | Cliente httpx com User-Agent, pausa de 100 ms e retry | — |
| `coleta/storage.py` | `existe(chave)` e `gravar_se_ausente(chave, corpo)` no S3 | config |
| `coleta/tcgcsv.py` | Busca produtos e preços da coleção no TCGCSV | http |
| `coleta/bcb.py` | Busca PTAX (todos os boletins do dia) e CDI (janela de 7 dias) | http |
| `coleta/__main__.py` | Orquestra as quatro chaves, registra o log e define o código de saída | keys, storage, tcgcsv, bcb |

## Ordem de implementação

Sequencial, porque cada passo usa o anterior. Não há paralelismo útil com um único desenvolvedor.

1. **Scaffold:** `uv`, Python, ruff, pytest, estrutura de pastas.
2. **Núcleo puro:** config, keys, datas em `America/Sao_Paulo`.
3. **Storage:** verificação de existência e gravação sem sobrescrita, testados com `moto`.
4. **HTTP compartilhado:** User-Agent, pausa e retry, testados com `respx`.
5. **Fontes:** TCGCSV e BCB, cada uma com testes de contrato simulado.
6. **Orquestração:** CLI com as regras de ja_existe, falhou e código de saída.
7. **Testes de integração:** fontes reais e idempotência.
8. **Agendamento:** ADR de Railway cron e configuração do serviço.
9. **Coleta de hoje:** execução manual depois das 20h UTC e verificação no bucket.

## Riscos e mitigação

| Risco | Mitigação |
|---|---|
| Gravar no bucket real durante os testes e poluir a série | Testes unitários usam `moto`. A integração só lê as fontes públicas e grava em um prefixo de teste fora de `tcg/raw/` (ou não grava, só verifica a resposta). |
| Coleta de hoje antes das 20h UTC pegar o preço de ontem | Execução manual só depois das 20h UTC. O log registra a hora UTC da execução. |
| Sobrescrita por corrida entre duas execuções | Verificação de existência antes de gravar. A chave é a única escrita da execução. |
| TCGCSV muda o formato do JSON | Teste de contrato com amostra real salva em `tests/fixtures/`. |
| Rate limit do TCGCSV | Pausa de 100 ms e três chamadas por dia, muito abaixo do limite de 10.000. |
| Falha de rede no meio do dia | Retry de 3 tentativas com espera exponencial. Falha final vira `falhou` no log e código de saída diferente de zero. |
| CDI não publicado no mesmo dia | Janela de 7 dias. A chave do dia guarda a janela inteira, então o dia útil anterior fica coberto. |

## Checkpoints de verificação

- Após o passo 3: testes de storage passam, nenhuma chamada de rede.
- Após o passo 5: uma chamada real manual a cada fonte retorna JSON válido e a amostra é salva em `tests/fixtures/`.
- Após o passo 6: execução local com `--data` de um dia útil grava as quatro chaves em um bucket de teste.
- Após o passo 7: duas execuções no mesmo dia não criam objeto novo.
- Após o passo 9: as quatro chaves de 2026-11-28 existem no bucket `tcg`.

## Fora deste plano

- Módulo `silver`, validação Pydantic e quarentena.
- Histórico do TCGCSV anterior a hoje.
- PriceCharting e API oficial do TCGplayer.
