"""Protótipo/conferência da regra de negócio (não carrega nada no banco).

Mostra também o efeito do denominador: população do ano (interpolada)
vs. população fixa de 2022 (como era antes).
"""
from pathlib import Path

import pandas as pd

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 20)

BASE = Path(__file__).resolve().parent.parent / "data"
obitos = pd.read_parquet(BASE / "sim_agregado.parquet")
pop = pd.read_parquet(BASE / "ibge_populacao.parquet")

GRUPO = {"Preta": "Negra", "Parda": "Negra",
         "Branca": "Não negra", "Amarela": "Não negra", "Indígena": "Não negra"}

ign = obitos[obitos.raca_cor == "Ignorado"].groupby("ano").obitos.sum()
obitos = obitos[obitos.raca_cor != "Ignorado"].copy()
obitos["grupo"] = obitos.raca_cor.map(GRUPO)
pop["grupo"] = pop.raca_cor.map(GRUPO)

ob = obitos.groupby(["ano", "grupo"]).obitos.sum()
pg_ano = pop.groupby(["ano", "grupo"]).populacao.sum()
pg_2022 = pop[pop.ano == 2022].groupby("grupo").populacao.sum()

taxa_ano = (ob / pg_ano.reindex(ob.index) * 100_000).unstack()
taxa_fixa = ob.unstack().div(pg_2022) * 100_000

ind_ob = obitos[obitos.raca_cor == "Indígena"].groupby("ano").obitos.sum()
ind_pop = pop[pop.raca_cor == "Indígena"].groupby("ano").populacao.sum()

res = pd.DataFrame({
    "taxa_negra": taxa_ano["Negra"],
    "taxa_nao_negra": taxa_ano["Não negra"],
    "taxa_indigena": ind_ob / ind_pop.reindex(ind_ob.index) * 100_000,
    "razao": taxa_ano["Negra"] / taxa_ano["Não negra"],
    "razao_pop_fixa_2022": taxa_fixa["Negra"] / taxa_fixa["Não negra"],
    "ignorados": ign,
})
print(res.round(2))
