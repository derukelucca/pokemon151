# Capability Map: Pokémon 151 como Ativo de Coleção

Status: approved (2026-11-28)
Coleção: SV: Scarlet & Violet 151 (groupId 23237, sigla MEW)

| Module id | Responsabilidade | Depende de |
|---|---|---|
| coleta | Coletor diário do TCGCSV, PTAX e CDI, gravado em `raw/` de forma idempotente | — |
| silver | Validação com Pydantic, contrato comum da turma, quarentena | coleta |
| gold | Esquema estrela no DuckDB, `ASOF JOIN` e decomposição cambial | silver |
| carteira | Cálculo das cinco carteiras do desafio e gravação em `gold_turma/` | gold |
| dashboard | Cinco perguntas em reais e painel do desafio no Streamlit | gold, carteira |

Build order: coleta → silver → gold → carteira → dashboard

Cada módulo tem sua spec em `specs/SPEC-<module-id>.md`. A spec de um módulo só é escrita quando o módulo anterior na ordem estiver aprovado, e cada uma passa pelo ciclo Specify → Plan → Tasks → Implement.
