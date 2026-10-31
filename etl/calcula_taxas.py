import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / "data"
obitos = pd.read_parquet(BASE / "sim_agregado.parquet")
pop = pd.read_parquet(BASE / "ibge_populacao.parquet")

GRUPO = {"Preta": "Negra", "Parda": "Negra",
         "Branca": "Não negra", "Amarela": "Não negra", "Indígena": "Não negra"}

ign = obitos[obitos.raca_cor == "Ignorado"].groupby("ano").obitos.sum()
obitos = obitos[obitos.raca_cor != "Ignorado"].copy()
obitos["grupo"] = obitos.raca_cor.map(GRUPO)
pop["grupo"] = pop.raca_cor.map(GRUPO)

ob = obitos.groupby(["ano", "grupo"]).obitos.sum().unstack()
pg = pop.groupby("grupo").populacao.sum()
print("População (Censo 2022):\n", pg, "\n")

taxa = ob.div(pg) * 100_000
taxa["razao_negra_nao_negra"] = taxa["Negra"] / taxa["Não negra"]
taxa["ignorados"] = ign
print(taxa.round(2))