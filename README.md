# Segmentação de clientes em atraso para a cobrança

> Projeto de portfólio com **dados fictícios**, gerados pelo próprio código. Nenhum número aqui vem de empresa real.

## A pergunta de negócio

Muitas empresas mandam **a mesma mensagem de cobrança para todos os clientes em atraso**. Só que quem esqueceu de pagar um boleto e quem está sem dinheiro há meses não reagem da mesma forma.

A pergunta é: **separar os clientes por comportamento e usar um tom de voz para cada grupo recupera mais dinheiro do que uma régua única?**

## Os dados

`src/gerar_dados.py` cria 20 mil clientes fictícios em atraso, com:

| Variável | O que é |
|---|---|
| `dias_atraso` | há quantos dias a conta está em aberto |
| `valor_em_aberto` | valor devido, em R$ |
| `pct_pagamentos_em_dia_12m` | % das contas pagas em dia nos últimos 12 meses |
| `qtd_atrasos_12m` | quantos atrasos o cliente teve em 12 meses |
| `meses_relacionamento` | há quanto tempo é cliente |
| `taxa_resposta_contatos` | % dos contatos que o cliente costuma responder |

A base simula também um teste: cada cliente recebeu, ao acaso, um de três tons de mensagem (**lembrete amigável**, **proposta de acordo** ou **tom firme**), e foi marcado se pagou em até 15 dias.

## Como a análise foi feita

1. **Preparação:** dias de atraso e valor têm poucos casos muito altos, então usei logaritmo nessas duas variáveis e deixei todas na mesma escala.
2. **Quantos grupos:** testei de 2 a 7 grupos e medi a separação com o índice de silhueta. Com 2 grupos a base só se divide em "bons" e "ruins", o que não ajuda a montar uma régua, então escolhi o melhor resultado a partir de 3: **4 grupos** (silhueta 0,47).
3. **Agrupamento:** K-Means, e depois dei a cada grupo um nome de negócio a partir das médias.
4. **Teste de tom de voz dentro de cada grupo:** comparei a taxa de pagamento dos três tons (teste qui-quadrado).

![Escolha do número de grupos](figuras/escolha_k.png)

## Os 4 grupos

| Grupo | % da base | Atraso médio | Valor médio | Pagou em dia (12m) | Atrasos (12m) | Responde contatos |
|---|---|---|---|---|---|---|
| **Esqueceu de pagar** | 38% | 7 dias | R$ 418 | 94% | 0,5 | 75% |
| **Aperto temporário** | 26% | 28 dias | R$ 1.604 | 80% | 1,5 | 58% |
| **Atraso recorrente** | 22% | 18 dias | R$ 800 | 38% | 6,5 | 42% |
| **Sem contato / atraso longo** | 13% | 90 dias | R$ 2.794 | 30% | 4,0 | 5% |

## Qual tom funciona em cada grupo

![Tom de voz por grupo](figuras/tom_por_grupo.png)

| Grupo | Melhor tom | Pagaram em 15 dias |
|---|---|---|
| Esqueceu de pagar | Lembrete amigável | 79% (tom firme: 64%) |
| Aperto temporário | Proposta de acordo | 52% (lembrete: 38%) |
| Atraso recorrente | Tom firme | 34% (lembrete: 28%) |
| Sem contato / atraso longo | Proposta de acordo | 11% |

Em todos os grupos a diferença entre os tons é estatisticamente significativa (p ≤ 0,001).

## O resultado para o negócio

| Régua | Pagam em 15 dias |
|---|---|
| Única: o melhor tom para todos (proposta de acordo) | 48,6% |
| **Personalizada: o melhor tom para cada grupo** | **53,0%** |

São **+4,5 pontos percentuais**, cerca de **890 clientes e R$ 430 mil recuperados a mais a cada 20 mil clientes em atraso**, sem custo extra de envio: só mudando quem recebe cada mensagem.

Outros pontos que a segmentação mostra:

- O grupo **"esqueceu de pagar"** responde mal ao tom firme. Cobrar com dureza um bom cliente que só esqueceu custa recuperação e relacionamento.
- O grupo **"sem contato"** quase não paga com nenhuma mensagem. Ali o caminho é outro canal (ligação, carta, assessoria de cobrança) e não mais mensagens.
- Os grupos viram um **indicador de acompanhamento**: se o grupo "atraso recorrente" cresce de um mês para o outro, é sinal para rever a política de crédito.

## Como rodar

```bash
pip install -r requirements.txt
python src/gerar_dados.py   # cria dados/clientes_em_atraso.csv
python src/analise.py       # imprime os resultados e salva os gráficos em figuras/
```

A coluna `perfil_real` só existe porque os dados são simulados: ela não entra no modelo e serve apenas para conferir que os grupos encontrados batem com os perfis usados na simulação (mais de 99% de acerto).

## Estrutura

```
├── dados/clientes_em_atraso.csv   # base fictícia gerada
├── figuras/                       # gráficos usados neste README
└── src/
    ├── gerar_dados.py             # simulação dos dados e do teste de tom de voz
    └── analise.py                 # segmentação e leitura do teste
```

---
Feito por [Marcela Masiero](https://github.com/marcelamasiero) · [LinkedIn](https://www.linkedin.com/in/marcelacmasiero)
