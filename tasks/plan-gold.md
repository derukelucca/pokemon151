# Plano técnico: módulo `gold`

Spec: `specs/SPEC-gold.md` (decisões em 2026-11-28)
Status: proposed

## Componentes

| Arquivo | Papel | Depende de |
|---|---|---|
| `gold/conexao.py` | Conexão DuckDB: `httpfs` com credenciais S3 ou pasta local | — |
| `gold/entrada.py` | Lista os Parquets da silver de todas as coleções e confere o schema de cada um; os que não batem ficam de fora com log | silver, conexao |
| `gold/consultas.py` | SQL de cada tabela: dimensões, `fato_preco_diario` com ASOF, `fato_cambio_diario` | entrada |
| `gold/escrita.py` | Grava as seis tabelas em `gold/group_id=23237/` com tipos fixos | consultas |
| `gold/__main__.py` | CLI `--origem`, `--destino`, contagens no log, passo no workflow | todos |

## Ordem de implementação

Sequencial: a entrada define o que a consulta recebe, e a consulta define o que a escrita grava.

1. **Scaffold e dependência:** `duckdb` via `uv add`, pacote `gold/`.
2. **Conexão e entrada:** conexão DuckDB com `httpfs`, listagem da silver, checagem de schema por arquivo, log dos ignorados.
3. **Dimensões:** `dim_colecao` (série por prefixo), `dim_produto` (categoria do selado), `dim_data`, `dim_acabamento`.
4. **Fato de câmbio:** `fato_cambio_diario` com o dia de calendário, PTAX e CDI (zero em dia sem taxa).
5. **Fato de preço:** `fato_preco_diario` com `ASOF JOIN` para reais e `data_ptax`.
6. **Escrita e CLI:** Parquet com tipos fixos, `--origem` e `--destino` locais, S3 por padrão.
7. **Integração:** gold a partir da silver local, reexecução idêntica, decomposição fecha.
8. **Workflow, ADR e README:** passo `gold` no `coleta.yml`, ADR 004, seção no README.
9. **Gold de hoje:** verificação no bucket depois de uma execução real. Fica pendente junto com a S9.

## Riscos e mitigação

| Risco | Mitigação |
|---|---|
| Silver de um colega com schema diferente quebra a gold | Checagem de schema por arquivo, com o arquivo ignorado e o nome no log. Teste com um arquivo de schema errado. |
| `httpfs` não consegue usar o endpoint da turma em modo path | Configurar `s3_url_style='path'` e o endpoint explicitamente. Validar na primeira leitura real (G7). |
| Testes gravarem no bucket compartilhado | Testes usam pasta local. A leitura via `httpfs` só é testada na integração real, marcada como `integration`, e só lê. |
| ASOF JOIN escolher cotação posterior | Teste com a semana de 09/10 a 13/10 e com o caso de fim de semana. A regra `p.data >= c.data` é testada explicitamente. |
| Schema da gold mudar entre execuções | Tipos definidos na consulta, com `CAST`, e teste de schema. |
| DuckDB baixar a extensão `httpfs` na primeira execução | Passo de instalação explícito. No GitHub Actions a extensão é baixada por execução, o que aumenta o tempo do job, mas não quebra. |

## Checkpoints

- Após o passo 2: a entrada lista a silver de todas as coleções e ignora um arquivo de schema errado, com log.
- Após o passo 5: `market_price_brl` bate com a conta à mão nos casos da semana de 09/10 a 13/10.
- Após o passo 7: a gold reconstruída duas vezes tem arquivos idênticos.
- Após o passo 8: o workflow roda a gold depois da silver, sem alterar o que já funciona.

## Fora deste plano

- Carteira do desafio e dashboard.
- Histórico anterior à coleta.

## Diagrama C4 (componentes)

```mermaid
C4Component
  Container_Boundary(gold, "gold") {
    Component(entrada, "entrada", "Python", "Lista a silver de todas as coleções e checa o schema de cada arquivo")
    Component(conexao, "conexao", "DuckDB httpfs", "Conexão com o bucket")
    Component(consultas, "consultas", "DuckDB SQL", "Dimensões e fatos com ASOF JOIN")
    Component(escrita, "escrita", "pyarrow", "Schemas da gold e Parquet")
    Component(main, "__main__", "CLI", "Orquestra a leitura, a construção e a gravação")
  }
  ContainerDb_Ext(silver_s3, "silver/", "S3 Parquet", "Entrada")
  ContainerDb_Ext(gold_s3, "gold/", "S3 Parquet", "Saída")
  Rel(main, entrada, "Usa")
  Rel(main, conexao, "Abre")
  Rel(entrada, silver_s3, "Lista")
  Rel(consultas, silver_s3, "Lê via DuckDB")
  Rel(main, consultas, "Constrói com")
  Rel(main, escrita, "Serializa com")
  Rel(escrita, gold_s3, "Grava")
```
