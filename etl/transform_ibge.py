import json
import re
import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / "data"
dados = json.loads((BASE / "ibge_raw.json").read_text(encoding="utf-8"))
df = pd.DataFrame(dados[1:])

df = df.rename(columns={
    "D1C": "uf_cod", "D4N": "raca_cor", "D6N": "idade_nome", "V": "valor",
})[["uf_cod", "raca_cor", "idade_nome", "valor"]]
# SIDRA: "-" = zero absoluto (não é dado faltante)
df["valor"] = pd.to_numeric(df["valor"].replace("-", "0"), errors="raise")
# print("Valores não numéricos (suprimidos):", int(df["valor"].isna().sum()))

def idade_simples(nome):
    """Devolve a idade em anos se for idade simples; senão None."""
    if nome == "Menos de 1 ano":
        return 0
    m = re.fullmatch(r"(\d+) anos?( ou mais)?", nome)
    return int(m.group(1)) if m else None

df["idade"] = df["idade_nome"].map(idade_simples)

# Mostra o que NÃO é idade simples, para a gente conhecer a tabela
outros = sorted(df.loc[df.idade.isna(), "idade_nome"].unique())
print("\nCategorias que não são idade simples:", len(outros))
print(outros)

# ---- VALIDAÇÃO: soma das idades simples == Total oficial ----
total = (df[df.idade_nome == "Total"]
         .set_index(["uf_cod", "raca_cor"])["valor"])
soma = (df[df.idade.notna()]
        .groupby(["uf_cod", "raca_cor"])["valor"].sum())
dif = (soma - total).abs()
print("\nMaior diferença entre soma das idades e o Total:", dif.max())

# Soma das 5 raças vs Total de raça
tot_raca = df[(df.idade_nome == "Total") & (df.raca_cor == "Total")]["valor"].sum()
soma_raca = df[(df.idade_nome == "Total") & (df.raca_cor != "Total")]["valor"].sum()
print("Mulheres no Brasil (Total):", int(tot_raca))
print("Soma das 5 raças:", int(soma_raca))

# ---- Saída final: UF x raça x faixa etária ----
pop = df[df.idade.notna() & (df.raca_cor != "Total")].copy()
pop["faixa_etaria"] = pd.cut(
    pop["idade"], [-1, 14, 24, 34, 44, 59, 200],
    labels=["0-14", "15-24", "25-34", "35-44", "45-59", "60+"])
pop = (pop.groupby(["uf_cod", "raca_cor", "faixa_etaria"], observed=True)
          .valor.sum().astype("int64").rename("populacao").reset_index())
pop.to_parquet(BASE / "ibge_populacao.parquet")
print("\nLinhas finais:", len(pop))
print(pop.head(8))