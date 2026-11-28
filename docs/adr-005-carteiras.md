# ADR 005: Regras de montagem das carteiras do desafio

Status: accepted (2026-11-28), antes de qualquer cálculo de carteira
Spec: `specs/SPEC-carteira.md`

## Contexto

O desafio compara cinco carteiras, cada uma com R$ 1.000,00 no primeiro dia de coleta (27/11/2026). A montagem usa só dados do primeiro dia, para evitar informação do futuro. As regras precisam estar fixadas antes do primeiro cálculo, para que não sejam ajustadas depois de ver o resultado.

## Decisões

### 1. Carteira `PPP` (regra do aluno)

Uma unidade de cada uma das três cartas de *Illustration Rare*, escolhidas pelo aluno antes de qualquer cálculo:

- Psyduck, 175/165, market US$ 50,29, cerca de R$ 278,76
- Poliwhirl, 176/165, market US$ 31,33, cerca de R$ 173,66
- Pikachu, 173/165, market US$ 47,96, cerca de R$ 265,84

Total cerca de R$ 718,26, com sobra de cerca de R$ 281,74 em caixa.

Histórico da escolha: a primeira proposta foi nove ilustrações raras dos primeiros Pokémon. Os preços do primeiro dia mostraram que ela não cabia nos R$ 1.000,00. Em seguida, a proposta foi os três iniciais de Kanto (Bulbasaur, Charmander, Squirtle). Eles também ficavam acima do orçamento. O aluno escolheu, então, Psyduck, Poliwhirl e Pikachu, que cabem. A carteira recebe o nome `PPP`.

### 2. Carteira `selado`

O selado de maior `market_price` com preço no primeiro dia cujo custo em unidades inteiras cabe nos R$ 1.000,00. A coleção não tem booster box. Com os dados de 27/11, a escolha pela regra é o Booster Bundle, com 1 unidade a cerca de R$ 892, com sobra de cerca de R$ 108.

Ao registrar a regra, notei um erro: a opção B foi descrita antes como Booster Pack, com 6 unidades. Pela regra, o Booster Bundle é a escolha correta. O aluno confirmou o Booster Bundle, com 1 unidade, em 2026-11-28.

### 3. Carteira `cesta_raras`

Regra literal do documento: R$ 100,00 em cada uma das 10 cartas de maior `market_price` no primeiro dia, em unidades inteiras. O aluno decidiu mantê-la.

Consequência esperada: as cartas de maior preço custam centenas de reais, então a maior parte da carteira deve ficar em caixa. Isso é resultado da regra, e não um erro de implementação. Ao analisar o resultado, a leitura deve considerar esse efeito.

### 4. Carteiras `dolar` e `cdi`

- `dolar`: R$ 1.000,00 convertidos pela PTAX de venda de 27/11 e mantidos em dólar, avaliados pela PTAX de compra de cada dia.
- `cdi`: R$ 1.000,00 corrigidos pela taxa DI de cada dia útil, com juros compostos.

### 5. Parâmetros de avaliação

- **Taxa de venda:** 15% do valor de mercado, como hipótese declarada. O resultado é mostrado com e sem a taxa.
- **Compra:** pela PTAX de venda, porque é a cotação que o colecionador paga.
- **Venda:** pela PTAX de compra, porque é a cotação que ele recebe.
- **Caixa:** rende a taxa DI em dias úteis.
- **Preço ausente:** usa o último preço observado, e o dia é marcado. Nada é inventado na silver ou na gold.

## Consequências

- A regra da carteira `PPP` não pode ser alterada depois do primeiro cálculo. Se for, o resultado deixa de ser comparável.
- A carteira `cesta_raras` deve ficar quase toda em caixa, e isso aparece no dashboard.

## Alternativas consideradas

- **Nove ilustrações raras:** descartada, porque não cabe nos R$ 1.000,00.
- **Os três iniciais de Kanto:** descartada, pelo mesmo motivo.
- **Ajustar a regra da cesta:** descartada pelo aluno, que decidiu manter a regra literal.

## Nota sobre o contrato comum

O contrato comum da turma (documento da disciplina) usa o rótulo `propria` para a carteira de regra do aluno. O aluno escolheu o nome `PPP`. Os dashboards dos colegas que filtrarem por `propria` não encontrarão esta carteira. O nome `PPP` é mantido, por decisão do aluno, e o aviso fica registrado para a turma.
