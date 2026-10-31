import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / "data"
NEEDED = ["DTOBITO", "SEXO", "RACACOR", "CAUSABAS", "CODMUNRES", "IDADE"]
RACA = {"1": "Branca", "2": "Preta", "3": "Amarela", "4": "Parda", "5": "Indígena"}
UFS = {"11","12","13","14","15","16","17","21","22","23","24","25","26","27",
       "28","29","31","32","33","35","41","42","43","50","51","52","53"}

def idade_em_anos(s):
    """IDADE do SIM: 1º dígito = unidade, resto = valor. Retorna anos (NaN se ignorada)."""
    unidade = s.str[0]
    valor = pd.to_numeric(s.str[1:], errors="coerce")
    anos = pd.Series(pd.NA, index=s.index, dtype="Float64")
    anos[unidade.isin(["1", "2", "3"])] = 0          # menos de 1 ano
    anos[unidade == "4"] = valor[unidade == "4"]
    anos[unidade == "5"] = 100 + valor[unidade == "5"]
    return anos

partes, descartes = [], {"uf_invalida": 0, "idade_ignorada": 0}

for f in sorted((BASE / "sim").rglob("*.csv")):
    with open(f, encoding="latin-1") as fh:
        h = fh.readline()
    sep = ";" if h.count(";") > h.count(",") else ","
    for ch in pd.read_csv(f, sep=sep, usecols=NEEDED, dtype=str,
                          chunksize=200_000, encoding="latin-1"):
        ch = ch[(ch.SEXO == "2") & ch.CAUSABAS.str[:3].between("X85", "Y09")].copy()
        ch["ano"] = ch.DTOBITO.str[-4:].astype(int)
        ch["uf_cod"] = ch.CODMUNRES.str[:2]
        ok_uf = ch.uf_cod.isin(UFS)
        descartes["uf_invalida"] += int((~ok_uf).sum())
        ch = ch[ok_uf]
        ch["raca_cor"] = ch.RACACOR.map(RACA).fillna("Ignorado")
        anos = idade_em_anos(ch.IDADE)
        descartes["idade_ignorada"] += int(anos.isna().sum())
        ch = ch[anos.notna()]
        ch["faixa_etaria"] = pd.cut(anos[anos.notna()].astype(float),
                                    [-1, 14, 24, 34, 44, 59, 200],
                                    labels=["0-14","15-24","25-34","35-44","45-59","60+"])
        partes.append(ch.groupby(["ano","uf_cod","raca_cor","faixa_etaria"],
                                 observed=True).size().rename("obitos").reset_index())

df = (pd.concat(partes)
        .groupby(["ano","uf_cod","raca_cor","faixa_etaria"], observed=True)
        .obitos.sum().reset_index())
df.to_parquet(BASE / "sim_agregado.parquet")

print("Descartados:", descartes)
print("Linhas:", len(df))
print(df.groupby("ano").obitos.sum())
print(df.groupby(["ano", "raca_cor"]).obitos.sum().unstack())