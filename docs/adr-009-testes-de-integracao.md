# ADR 009: Testes de integração com container S3 (RustFS) e cassete VCR

Status: accepted (2026-11-28)
Complementa: o plano de testes de `specs/SPEC-coleta.md`, que usava moto e respx como únicos testes

## Contexto

O piso do material pede dois testes de integração: VCR para o TCGCSV e Testcontainers para o armazenamento S3. Os testes unitários usavam `moto` e `respx`, o que não exercita um servidor real.

Ao tentar usar o MinIO, a imagem oficial `minio/minio` não estava disponível para download sem autenticação: o Docker Hub retornava "repository does not exist" e o Quay exigia login. O `bitnami/minio` também não estava mais publicado.

## Decisões

1. **VCR para o TCGCSV.** `vcrpy` com um cassete real em `tests/cassettes/tcgcsv_colecao_151.yaml`, gravado com grupos, produtos e preços da coleção 151. Os testes rodam com `record_mode="none"`, então nunca chamam a rede. Dependência de desenvolvimento aprovada.
2. **Testcontainers para o armazenamento S3, com RustFS no lugar do MinIO.** `rustfs/rustfs:latest` sobe por `DockerContainer` genérico. Dependência de desenvolvimento aprovada: `testcontainers[minio]`, que traz o cliente usado pelo Testcontainers.
3. **Por que RustFS.** Está publicada sem login, é open source (Apache 2.0) e é o mesmo servidor do bucket real da turma. O teste fica mais próximo do ambiente de produção.
4. **Desvio do enunciado.** O material pede MinIO. A troca foi aprovada pelo aluno e fica registrada aqui. Se o MinIO voltar a ficar disponível, a troca é direta: só muda a imagem e as variáveis de ambiente do fixture em `tests/integration/test_storage_rustfs.py`.
5. **Os testes unitários continuam com moto.** Eles são rápidos e não dependem de Docker. O teste de integração cobre a mesma regra (não sobrescrever) contra um servidor real.

## Consequências

- `pytest -m integration` exige Docker em execução.
- O cassete do TCGCSV precisa ser regravado se a API mudar. O comando está na seção de testes do README.
- O custo do cassete é de cerca de 450 KB no repositório.
