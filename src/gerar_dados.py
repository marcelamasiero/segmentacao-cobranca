"""
Gera uma base FICTÍCIA de clientes em atraso e o resultado de um teste de
tom de voz na régua de cobrança.

Nenhum dado real é usado. A base nasce de quatro perfis "escondidos" de
comportamento de pagamento; a análise precisa redescobri-los só olhando os dados.

Uso:
    python src/gerar_dados.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEMENTE = 7
N_CLIENTES = 20_000
PASTA_DADOS = Path(__file__).resolve().parents[1] / "dados"

# Perfis escondidos: (peso, dias de atraso, valor em aberto, % pagamentos em dia 12m,
#                     atrasos 12m, meses de relacionamento, taxa de resposta a contatos)
PERFIS = {
    "esqueceu":          (0.38, (7, 3),   (420, 150),  (0.94, 0.04), (0.5, 0.5), (42, 16), (0.75, 0.10)),
    "aperto_temporario": (0.27, (28, 7),  (1600, 450), (0.80, 0.06), (1.5, 0.8), (32, 14), (0.58, 0.12)),
    "atraso_recorrente": (0.22, (18, 6),  (800, 250),  (0.38, 0.08), (6.5, 1.5), (24, 10), (0.42, 0.12)),
    "sem_contato":       (0.13, (90, 20), (2800, 800), (0.30, 0.10), (4.0, 1.5), (12, 6),  (0.05, 0.04)),
}

# Probabilidade de pagar em até 15 dias, por perfil e tom de voz da mensagem
EFEITO_TOM = {
    #                    lembrete amigável, proposta de acordo, tom firme
    "esqueceu":          (0.78, 0.70, 0.64),
    "aperto_temporario": (0.38, 0.52, 0.33),
    "atraso_recorrente": (0.27, 0.31, 0.36),
    "sem_contato":       (0.06, 0.12, 0.09),
}
TONS = ["lembrete_amigavel", "proposta_acordo", "tom_firme"]


def _normal_truncada(rng, media, desvio, n, minimo, maximo=None):
    x = rng.normal(media, desvio, n)
    return np.clip(x, minimo, maximo)


def gerar(semente: int = SEMENTE) -> pd.DataFrame:
    rng = np.random.default_rng(semente)
    nomes = list(PERFIS)
    pesos = np.array([PERFIS[p][0] for p in nomes])
    perfil = rng.choice(nomes, size=N_CLIENTES, p=pesos / pesos.sum())

    partes = []
    for nome in nomes:
        n = int((perfil == nome).sum())
        _, atraso, valor, em_dia, atrasos, rel, resp = PERFIS[nome]
        partes.append(
            pd.DataFrame(
                {
                    "perfil_real": nome,
                    "dias_atraso": _normal_truncada(rng, *atraso, n, 1).round().astype(int),
                    "valor_em_aberto": _normal_truncada(rng, *valor, n, 50).round(2),
                    "pct_pagamentos_em_dia_12m": _normal_truncada(rng, *em_dia, n, 0, 1).round(3),
                    "qtd_atrasos_12m": _normal_truncada(rng, *atrasos, n, 0).round().astype(int),
                    "meses_relacionamento": _normal_truncada(rng, *rel, n, 1).round().astype(int),
                    "taxa_resposta_contatos": _normal_truncada(rng, *resp, n, 0, 1).round(3),
                }
            )
        )
    df = pd.concat(partes, ignore_index=True).sample(frac=1, random_state=semente).reset_index(drop=True)
    df.insert(0, "id_cliente", np.arange(1, len(df) + 1))

    # Teste: cada cliente recebe um dos três tons, ao acaso
    df["tom_mensagem"] = rng.choice(TONS, size=len(df))
    prob = np.array([EFEITO_TOM[p][TONS.index(t)] for p, t in zip(df["perfil_real"], df["tom_mensagem"])])
    df["pagou_em_15_dias"] = rng.random(len(df)) < prob
    return df


if __name__ == "__main__":
    PASTA_DADOS.mkdir(exist_ok=True)
    base = gerar()
    caminho = PASTA_DADOS / "clientes_em_atraso.csv"
    base.to_csv(caminho, index=False)
    print(f"{len(base):,} clientes fictícios salvos em {caminho}")
