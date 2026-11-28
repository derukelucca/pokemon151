# Spec: Coleta diária (módulo `coleta`) — V1

Status: approved (2026-11-28)
Módulo: `coleta` (ver `specs/capability-map.md`)
Coleção: SV: Scarlet & Violet 151, groupId 23237

## Objective

Todo dia, um job agendado no Railway coleta a fonte de dados do dia e grava a resposta original, sem alteração, no bucket `tcg` do RustFS da turma. São três fontes:

- **TCGCSV (TCGplayer):** produtos e preços da coleção 23237
- **PTAX (Banco Central):** cotações do dólar de todos os boletins do dia
- **CDI (SGS série 12):** taxa DI diária

A camada `raw/` é a única fonte de verdade. As camadas silver e gold são derivadas e serão construídas em módulos posteriores a partir dela.

Usuário: o próprio aluno, que precisa de uma série histórica completa e confiável para as perguntas do dashboard e para o desafio da carteira.

Sucesso significa: a série bruta da coleção, da PTAX e do CDI existe, sem lacunas evitáveis, sem sobrescrita e sem dado inventado, e o job roda sozinho todos os dias.

## Tech Stack

- Python: última versão estável no momento da implementação (verificar em python.org antes de fixar a versão no `pyproject.toml`)
- HTTP: `httpx`
- Armazenamento: `boto3` (S3 compatível, path-style)
- Testes: `pytest`, `pytest-mock` ou `respx` para simular HTTP, e `moto` para simular S3
- Qualidade: `ruff`
- Gerenciador de dependências: `uv`
- Agendamento: cron do Railway, em UTC

## Commands

```
Install:      uv sync
Test:         uv run pytest
Test (unit):  uv run pytest tests/unit
Test (int):   uv run pytest tests/integration -m integration
Lint:         uv run ruff check . && uv run ruff format --check .
Run (dia):    uv run python -m coleta --data 2026-11-28
Run (hoje):   uv run python -m coleta
```

`uv run python -m coleta` sem `--data` usa a data de hoje em `America/Sao_Paulo`.

## Project Structure

```
coleta/
  __main__.py     → CLI: parse de --data, execução das três fontes
  config.py       → leitura das variáveis S3_* e GROUP_ID=23237
  tcgcsv.py       → cliente do TCGCSV (groups, products, prices)
  bcb.py          → cliente da PTAX e do CDI
  storage.py      → gravação em raw/ com checagem de existência
  keys.py         → montagem das chaves de objeto
tests/
  unit/           → testes sem rede, com HTTP e S3 simulados
  integration/    → testes com TCGCSV e BCB reais (marcados como integration)
specs/            → SPEC-coleta.md, capability-map.md
docs/             → ADRs, incluindo a escolha de Railway
.env.example      → variáveis S3_* sem valores reais
```

## Chaves de objeto

Seguem exatamente o contrato do documento da disciplina:

```
raw/tcgplayer/group_id=23237/data=AAAA-MM-DD/products.json
raw/tcgplayer/group_id=23237/data=AAAA-MM-DD/prices.json
raw/bcb_ptax/group_id=23237/data=AAAA-MM-DD/cotacao.json
raw/bcb_cdi/group_id=23237/data=AAAA-MM-DD/cdi.json
```

A PTAX e o CDI são iguais para todos os alunos, mas cada aluno grava a sua cópia na partição da própria coleção.

## Code Style

```python
def chave_raw(fonte: str, data: date, arquivo: str) -> str:
    return f"raw/{fonte}/group_id={GROUP_ID}/data={data.isoformat()}/{arquivo}"
```

- Funções pequenas, tipadas, sem classes quando uma função basta.
- Nomes em português para o domínio (`cotacao`, `taxa_dia`, `acabamento`), nomes técnicos em inglês (`httpx`, `boto3`).
- Nenhum `print`: logs com `logging`, com contagem de linhas e status HTTP de cada fonte.
- Nenhuma credencial no código: tudo vem de variáveis de ambiente.
- Sem comentários óbvios: comentar só regras de negócio (por exemplo, por que a janela do CDI começa antes da data do dia).

## Regras de coleta

Estas regras vêm do documento da disciplina e são obrigatórias:

- **User-Agent** próprio em cada requisição ao TCGCSV: `colecao-151/1.0`
- **Pausa** de pelo menos 100 ms entre chamadas ao TCGCSV
- **Limite:** no máximo 10.000 requisições por dia. A coleta usa 3 chamadas ao TCGCSV por dia.
- **Horário:** o TCGCSV atualiza por volta de 20h UTC. O job roda às **21h UTC** (18h de Brasília), para que o preço gravado seja o do dia.
- **PTAX:** o boletim de fechamento sai por volta de 13h de Brasília, então o job das 18h já o encontra.
- **CDI:** a taxa de um dia útil só aparece na manhã seguinte. Por isso, a janela consultada em cada dia começa 7 dias antes da data do job, e a chave do dia guarda essa janela inteira.
- **Scraping:** nenhuma página HTML é coletada nesta V1. O PriceCharting está fora do escopo.

## Comportamento

1. Determina a data `D` do job (hoje em `America/Sao_Paulo`, ou `--data`).
2. Para cada uma das quatro chaves de `D`, verifica se o objeto já existe no bucket `tcg`.
   - Se existir, não consulta a fonte para essa chave e registra `ja_existe` no log.
   - Se não existir, consulta a fonte, grava o corpo original em JSON e registra `gravado`.
3. Erros de rede ou HTTP 5xx: até 3 tentativas com espera exponencial. Após a última tentativa, registra `falhou` para aquela chave e continua com as outras. O job termina com código de saída diferente de zero se qualquer chave falhar.
4. Nunca sobrescreve e nunca apaga objeto em `raw/`.
5. Dia não útil: a PTAX retorna lista vazia. A resposta vazia é gravada mesmo assim, para que a chave exista e a lacuna seja explícita.

## Testing Strategy

- **Unitários** (`tests/unit/`, sem rede):
  - montagem das chaves para uma data
  - parse da janela do CDI e da data no formato MM-DD-AAAA da PTAX
  - a regra de não sobrescrever: se a chave existe, nenhuma chamada HTTP é feita
  - retry: 5xx é tentado 3 vezes, 4xx não é tentado
  - dia não útil grava lista vazia
- **Integração** (`tests/integration/`, marcados como `integration`, rodam com rede):
  - uma coleta real para uma data útil recente grava as quatro chaves
  - rodar duas vezes no mesmo dia não cria versão nova (`ja_existe` na segunda)
- Cobertura mínima: 80% em `coleta/`.
- O bucket de testes é simulado com `moto` nos unitários. Nenhum teste grava no bucket real da turma, para não poluir a série de todos.

## Boundaries

- **Always:**
  - checar a existência da chave antes de gravar
  - gravar a resposta original sem transformar
  - enviar o User-Agent e a pausa ao TCGCSV
  - ler credenciais de variáveis de ambiente
  - registrar a contagem de cada chave no log
- **Ask first:**
  - mudar o horário do job
  - adicionar uma fonte nova (PriceCharting, API oficial do TCGplayer)
  - mudar a janela do CDI
  - mudar o formato ou o nome de qualquer chave em `raw/`
- **Never:**
  - sobrescrever ou apagar objeto em `raw/`
  - preencher lacuna com valor inventado ou copiado de outro dia
  - gravar `.env` ou credenciais no repositório
  - contornar desafio anti-robô ou ignorar `robots.txt`
  - gravar dados de teste no bucket real `tcg`

## Success Criteria

1. Após uma execução com sucesso, o bucket `tcg` contém as quatro chaves de `D` com o corpo original.
2. Duas execuções no mesmo `D` deixam exatamente os mesmos objetos, sem versão nova e sem duplicação.
3. Uma falha em uma fonte não impede a gravação das outras, e o código de saída reflete a falha.
4. Em um sábado, domingo ou feriado, a PTAX grava uma lista vazia e não há erro.
5. A chave da janela do CDI contém pelo menos os 7 dias anteriores à data do job.
6. Todas as requisições ao TCGCSV têm o User-Agent `colecao-151/1.0` e pausa de pelo menos 100 ms.
7. O job no Railway roda às 21h UTC todos os dias durante o período de coleta, e um dia perdido aparece no log como `falhou`.
8. Testes unitários passam sem rede e sem credenciais.

## Out of Scope (Deferred)

- **Silver e validação Pydantic:** pertencem ao módulo `silver`.
- **Quarentena de registros inválidos:** pertence ao módulo `silver`.
- **Histórico anterior à coleta pelo arquivo diário do TCGCSV:** é o "ir além" do documento, depois da V1.
- **PriceCharting e API oficial do TCGplayer:** o PriceCharting exige assinatura e a API oficial não libera chaves novas. Ficam para uma versão posterior.
- **Alertas de variação:** pertencem ao "ir além".
- **Coleta de SKU por condição:** a fonte não publica esse dado.

## Achados da implementação

- **Tipo do boletim PTAX:** a API devolve `tipoBoletim` como `Fechamento PTAX` (também `Abertura` e `Intermediário`). O documento da disciplina diz `Fechamento`. Silver deve filtrar pelo valor real, `Fechamento PTAX`. Verificado em 27/11/2026 pelo teste de integração.

## Decisões (respostas às perguntas de aprovação)

1. Janela do CDI de 7 dias: aprovada.
2. `uv` como gerenciador de dependências: aprovado.
3. Agendamento por cron de serviço no Railway: registrar em ADR em `docs/`.
4. Coleta de hoje (28/11/2026): feita manualmente depois das 20h UTC, para que o preço gravado seja o do dia. A execução automática começa em 21h UTC a partir de amanhã.
