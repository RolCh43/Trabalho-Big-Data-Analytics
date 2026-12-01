import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent.parent / "data"
CENSOS = (2010, 2022)
ANOS_SAIDA = range(2010, 2026)   # anos para os quais estimamos a população
BINS = [-1, 14, 24, 34, 44, 59, 200]
FAIXAS = ["0-14", "15-24", "25-34", "35-44", "45-59", "60+"]

dados = json.loads((BASE / "ibge_raw.json").read_text(encoding="utf-8"))
df = pd.DataFrame(dados[1:]).rename(columns={
    "D1C": "uf_cod", "D3N": "ano", "D4N": "raca_cor", "D6N": "idade_nome", "V": "valor",
})[["ano", "uf_cod", "raca_cor", "idade_nome", "valor"]]
df["ano"] = df["ano"].astype(int)
faltam = set(CENSOS) - set(df["ano"])
if faltam:
    raise SystemExit(f"ibge_raw.json não tem os anos {sorted(faltam)}. "
                     "Rode de novo: python etl/extract_sidra.py")
# No SIDRA, "-" = zero absoluto. Qualquer outro símbolo (..., X) faz o script parar.
df["valor"] = pd.to_numeric(df["valor"].replace("-", "0"), errors="raise")


def idade_simples(nome):
    """Devolve a idade em anos se for idade simples; senão None."""
    if nome == "Menos de 1 ano":
        return 0
    m = re.fullmatch(r"(\d+) anos?( ou mais)?", nome)
    return int(m.group(1)) if m else None


df["idade"] = df["idade_nome"].map(idade_simples)

outros = sorted(df.loc[df.idade.isna(), "idade_nome"].unique())
print("Categorias que não são idade simples:", len(outros))

# ---- Validação 1: soma das idades simples == Total oficial (por ano, UF, raça)
total = df[df.idade_nome == "Total"].set_index(["ano", "uf_cod", "raca_cor"])["valor"]
soma = df[df.idade.notna()].groupby(["ano", "uf_cod", "raca_cor"])["valor"].sum()
print("Maior diferença entre soma das idades e o Total:", (soma - total).abs().max())

# ---- Validação 2: soma das 5 raças vs Total (em 2010 a diferença = "sem declaração")
for ano in CENSOS:
    d = df[(df.ano == ano) & (df.idade_nome == "Total")]
    tot = int(d[d.raca_cor == "Total"].valor.sum())
    s5 = int(d[d.raca_cor != "Total"].valor.sum())
    print(f"{ano}: mulheres (Total) = {tot:,} | soma das 5 raças = {s5:,} | "
          f"diferença = {tot - s5:,}")

# ---- População dos censos por UF x raça x faixa etária
pop = df[df.idade.notna() & (df.raca_cor != "Total")].copy()
pop["faixa_etaria"] = pd.cut(pop["idade"], BINS, labels=FAIXAS).astype(str)
censo = pop.groupby(["ano", "uf_cod", "raca_cor", "faixa_etaria"])["valor"].sum()
largo = censo.unstack("ano", fill_value=0)          # colunas: 2010 e 2022
p0 = largo[CENSOS[0]].to_numpy(dtype=float)
p1 = largo[CENSOS[1]].to_numpy(dtype=float)

# ---- Estimativa anual: interpolação GEOMÉTRICA entre os censos
#   P(t) = P2010 * (P2022 / P2010) ^ ((t - 2010) / 12)
# Depois de 2022 a mesma fórmula extrapola a tendência.
# Se alguma das pontas for 0, usa interpolação linear (não negativa).
partes = []
with np.errstate(divide="ignore", invalid="ignore"):
    for ano in ANOS_SAIDA:
        t = (ano - CENSOS[0]) / (CENSOS[1] - CENSOS[0])
        geo = p0 * (p1 / p0) ** t
        lin = np.clip(p0 + (p1 - p0) * t, 0, None)
        est = np.where((p0 > 0) & (p1 > 0), geo, lin)
        fonte = ("Censo" if ano in CENSOS else
                 "Interpolada" if CENSOS[0] < ano < CENSOS[1] else "Extrapolada")
        partes.append(pd.DataFrame({"populacao": np.round(est).astype("int64")},
                                   index=largo.index).reset_index()
                        .assign(ano=ano, fonte_pop=fonte))

saida = pd.concat(partes, ignore_index=True)[
    ["ano", "uf_cod", "raca_cor", "faixa_etaria", "populacao", "fonte_pop"]]

# Conferência: nos anos de censo a estimativa tem que ser igual ao censo
for ano in CENSOS:
    est = saida[saida.ano == ano].set_index(["uf_cod", "raca_cor", "faixa_etaria"]).populacao
    assert (est.sort_index() == censo.loc[ano].sort_index()).all(), f"erro em {ano}"

saida.to_parquet(BASE / "ibge_populacao.parquet", index=False)
print("\nLinhas finais:", len(saida))
print(saida.pivot_table(index="ano", columns="raca_cor", values="populacao",
                        aggfunc="sum").astype(int))
