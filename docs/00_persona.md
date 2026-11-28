# Persona

**Nome:** colecionador de cartas Pokémon (persona de referência, sem nome próprio).

**Quem é:** adulto que coleciona cartas Pokémon por gosto e como reserva de valor. Compra cartas avulsas e produtos selados (Booster Bundle, Elite Trainer Box, Mini Tin, Collection) e guarda tudo fechado ou em bom estado.

**O que quer saber:**
- Se vale mais a pena comprar um selado para guardar do que cartas avulsas de raridade alta.
- Quais cartas da coleção mais valorizaram e quais caíram, em reais, e não só em dólar.
- Se o valor de uma coleção (como a SV: Scarlet & Violet 151) segue o câmbio ou a própria carta.
- Se guardar em caixa (CDI) ou em dólar teria rendido mais do que a coleção.

**Como usa o sistema:**
- Abre o dashboard Streamlit na própria máquina para olhar as tendências. (Premissa: a frequência de uso não foi medida.)
- Não acompanha o pipeline no dia a dia. Quando um dia falha, o aviso chega pelo Datadog (monitor de coleta sem dados).

**O que não quer:**
- Número sem explicação. Toda medida traz a fonte, a data e a hipótese (por exemplo, a taxa de venda de 15%).
- Preço inventado. Se o dia não foi coletado, o sistema mostra a lacuna, e não preenche.

**Limites:**
- Não compra nem vende pelo sistema. O sistema não dá recomendação de compra.
