"""
Segmentação de clientes em atraso e escolha do tom de voz por grupo.

Etapas:
  1. Padroniza as variáveis de comportamento e escolhe o número de grupos (silhueta)
  2. Agrupa os clientes com K-Means e descreve cada grupo
  3. Lê o teste de tom de voz dentro de cada grupo (qui-quadrado)
  4. Compara a régua única com a régua personalizada por grupo

A coluna `perfil_real` existe só porque os dados são simulados: ela NÃO entra
no modelo e serve apenas para conferir, no fim, se os grupos fazem sentido.

Uso:
    python src/analise.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

RAIZ = Path(__file__).resolve().parents[1]
VARIAVEIS = [
    "dias_atraso",
    "valor_em_aberto",
    "pct_pagamentos_em_dia_12m",
    "qtd_atrasos_12m",
    "meses_relacionamento",
    "taxa_resposta_contatos",
]
TONS = {"lembrete_amigavel": "Lembrete amigável", "proposta_acordo": "Proposta de acordo", "tom_firme": "Tom firme"}
CORES_TONS = ["#7fb7d6", "#2a6f97", "#e07a5f"]


def escolher_k(X, ks=range(2, 8), amostra=4000, semente=0):
    rng = np.random.default_rng(semente)
    idx = rng.choice(len(X), size=min(amostra, len(X)), replace=False)
    notas = {}
    for k in ks:
        modelo = KMeans(n_clusters=k, n_init=10, random_state=semente).fit(X)
        notas[k] = silhouette_score(X[idx], modelo.labels_[idx])
    return notas


def nomear_grupos(perfil: pd.DataFrame) -> dict:
    """Dá nomes de negócio aos grupos a partir das médias (regras simples e explícitas)."""
    nomes = {}
    for g, linha in perfil.iterrows():
        if linha["taxa_resposta_contatos"] < 0.2:
            nomes[g] = "Sem contato / atraso longo"
        elif linha["pct_pagamentos_em_dia_12m"] > 0.85:
            nomes[g] = "Esqueceu de pagar"
        elif linha["qtd_atrasos_12m"] >= 4:
            nomes[g] = "Atraso recorrente"
        else:
            nomes[g] = "Aperto temporário"
    return nomes


def teste_tons(df: pd.DataFrame) -> pd.DataFrame:
    linhas = []
    for grupo, d in df.groupby("grupo"):
        taxa = d.groupby("tom_mensagem")["pagou_em_15_dias"].agg(["mean", "size"])
        tabela = pd.crosstab(d["tom_mensagem"], d["pagou_em_15_dias"])
        p = stats.chi2_contingency(tabela).pvalue
        melhor = taxa["mean"].idxmax()
        linha = {"grupo": grupo, "clientes": len(d), "p_valor": p, "melhor_tom": TONS[melhor]}
        for tom in TONS:
            linha[TONS[tom]] = taxa.loc[tom, "mean"]
        linhas.append(linha)
    return pd.DataFrame(linhas).set_index("grupo")


def grafico_k(notas: dict, caminho: Path):
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.plot(list(notas), list(notas.values()), "o-", color="#2a6f97")
    ax.set_xlabel("Número de grupos (k)")
    ax.set_ylabel("Silhueta média")
    ax.set_title("Escolha do número de grupos", loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(caminho, dpi=150)
    plt.close(fig)


def grafico_tons(resultado: pd.DataFrame, caminho: Path):
    fig, ax = plt.subplots(figsize=(8.5, 4))
    grupos = resultado.index.tolist()
    x = np.arange(len(grupos))
    largura = 0.26
    for i, (tom, cor) in enumerate(zip(TONS.values(), CORES_TONS)):
        valores = resultado[tom] * 100
        ax.bar(x + (i - 1) * largura, valores, largura, label=tom, color=cor)
        for xi, v in zip(x, valores):
            ax.text(xi + (i - 1) * largura, v + 1, f"{v:.0f}%", ha="center", fontsize=8)
    ax.set_xticks(x, grupos)
    ax.set_ylabel("Pagaram em até 15 dias (%)")
    ax.set_title("Qual tom de voz recupera mais, em cada grupo (dados fictícios)", loc="left")
    ax.legend(frameon=False, ncol=3, loc="upper right")
    ax.set_ylim(0, 100)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(caminho, dpi=150)
    plt.close(fig)


def main():
    df = pd.read_csv(RAIZ / "dados" / "clientes_em_atraso.csv")
    figuras = RAIZ / "figuras"
    figuras.mkdir(exist_ok=True)

    # Dias de atraso e valor têm cauda longa: o log evita que poucos casos extremos dominem os grupos
    entrada = df[VARIAVEIS].copy()
    entrada["dias_atraso"] = np.log1p(entrada["dias_atraso"])
    entrada["valor_em_aberto"] = np.log1p(entrada["valor_em_aberto"])
    X = StandardScaler().fit_transform(entrada)

    print("\n=== 1. Escolha do número de grupos (silhueta) ===")
    notas = escolher_k(X)
    for k, s in notas.items():
        print(f"k = {k}: {s:.3f}")
    # k = 2 costuma separar só "bons" e "ruins", o que não ajuda a montar uma régua.
    # Por isso a escolha olha a partir de 3 grupos.
    k = max((k for k in notas if k >= 3), key=notas.get)
    print(f"Escolhido: k = {k} (melhor silhueta a partir de 3 grupos)")
    grafico_k(notas, figuras / "escolha_k.png")

    print("\n=== 2. Perfil de cada grupo ===")
    modelo = KMeans(n_clusters=k, n_init=10, random_state=0).fit(X)
    df["grupo_id"] = modelo.labels_
    perfil = df.groupby("grupo_id")[VARIAVEIS].mean()
    nomes = nomear_grupos(perfil)
    df["grupo"] = df["grupo_id"].map(nomes)
    perfil.index = perfil.index.map(nomes)
    perfil["clientes"] = df["grupo"].value_counts()
    perfil["participacao"] = perfil["clientes"] / len(df)
    print(perfil.round(2).to_string())

    print("\nConferência com o perfil simulado (só possível porque os dados são fictícios):")
    pureza = pd.crosstab(df["grupo"], df["perfil_real"], normalize="index").max(axis=1)
    print(pureza.round(3).to_string())

    print("\n=== 3. Teste de tom de voz dentro de cada grupo ===")
    resultado = teste_tons(df)
    print(resultado.round(3).to_string())
    grafico_tons(resultado, figuras / "tom_por_grupo.png")

    print("\n=== 4. Régua única x régua personalizada ===")
    taxa_por_tom = df.groupby("tom_mensagem")["pagou_em_15_dias"].mean()
    melhor_unico = taxa_por_tom.idxmax()
    taxa_unica = taxa_por_tom.max()
    # Régua personalizada: cada grupo recebe o tom que venceu no próprio grupo
    melhor_por_grupo = df.groupby(["grupo", "tom_mensagem"])["pagou_em_15_dias"].mean().groupby(level=0).max()
    pesos = df["grupo"].value_counts(normalize=True)
    taxa_personalizada = (melhor_por_grupo * pesos).sum()
    # Valor: em cada grupo, clientes a mais que pagam x valor médio em aberto daquele grupo
    taxa_unica_grupo = df[df["tom_mensagem"] == melhor_unico].groupby("grupo")["pagou_em_15_dias"].mean()
    por_grupo = pd.DataFrame({
        "clientes": df["grupo"].value_counts(),
        "ganho_taxa": melhor_por_grupo - taxa_unica_grupo,
        "valor_medio": df.groupby("grupo")["valor_em_aberto"].mean(),
    })
    por_grupo["clientes_a_mais"] = por_grupo["clientes"] * por_grupo["ganho_taxa"]
    por_grupo["valor_a_mais"] = por_grupo["clientes_a_mais"] * por_grupo["valor_medio"]
    # Mesma ponderação por grupo nas duas réguas, para a comparação ser justa
    taxa_unica = (taxa_unica_grupo * pesos).sum()
    print(f"Melhor tom único para todos: {TONS[melhor_unico]} -> {taxa_unica:.1%} pagam em 15 dias")
    print(f"Régua personalizada por grupo: {taxa_personalizada:.1%} pagam em 15 dias")
    print(por_grupo.round(2).to_string())
    print(f"Ganho: +{(taxa_personalizada - taxa_unica) * 100:.1f} p.p., cerca de {por_grupo['clientes_a_mais'].sum():,.0f} "
          f"clientes e R$ {por_grupo['valor_a_mais'].sum():,.0f} recuperados a mais a cada {len(df):,} clientes em atraso")

if __name__ == "__main__":
    main()
