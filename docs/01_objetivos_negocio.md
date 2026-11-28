# Objetivos de negócio

## Objetivo principal

Transformar a cotação diária de cartas e produtos selados da coleção SV: Scarlet & Violet 151 (groupId 23237, TCGplayer) em uma base confiável para decidir se essas cartas funcionam como ativo de coleção, em reais e com o câmbio do dia.

## Objetivos específicos

| ID | Objetivo | Medida de sucesso |
|---|---|---|
| OB-01 | Manter uma série diária sem lacunas não explicadas | Cada dia tem coleta registrada ou lacuna documentada no README |
| OB-02 | Converter todos os preços para reais com a cotação do dia | Toda linha da gold tem `cotacao_aplicada` e `data_ptax` não posterior à data |
| OB-03 | Responder às cinco perguntas de negócio no dashboard | Cinco seções com dados, ou mensagem de dados insuficientes |
| OB-04 | Comparar o selado com cartas avulsas, com CDI e com dólar | Placar com as carteiras de R$ 1.000, com e sem taxa de venda |
| OB-05 | Detectar uma falha do pipeline no mesmo dia | Monitor de coleta sem dados avisa às 22h UTC |
| OB-06 | Permitir que um colega reconstrua os dados a partir do bruto | Reprocessamento idêntico, com evidência em `docs/evidencias/` |

## Perguntas de negócio

1. Quais cartas mais valorizaram e desvalorizaram, em reais?
2. O selado guardou valor melhor que as cartas avulsas?
3. Qual coleção da turma valorizou mais?
4. Onde está concentrado o valor de cada coleção?
5. Quais cartas deram mais retorno para o risco?
6. Desafio: qual das carteiras de R$ 1.000 ficou com mais valor no último dia?

## Fora do escopo

- Recomendação de compra ou venda.
- Preço de outras fontes (PriceCharting, eBay, API oficial do TCGplayer).
- Histórico anterior a 27/11/2026: a fonte publica só o preço do dia.
- Dashboard público: fica na máquina local.

## Premissas que precisam ser explicadas na entrega

- A taxa de venda de 15% é uma hipótese. O placar mostra o resultado com e sem ela.
- A coleção é de 2023, fora da regra de 2024. A exceção foi aceita pelo aluno.
- O CDI rende só em dia útil.
