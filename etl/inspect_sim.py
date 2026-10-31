import pandas as pd
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "sim"
NEEDED = ["DTOBITO", "SEXO", "RACACOR", "CAUSABAS", "CODMUNRES", "IDADE"]

arquivos = sorted(DATA.rglob("*.csv"))
print("Pasta:", DATA)
print("Arquivos encontrados:", [a.name for a in arquivos] or "NENHUM")

for f in arquivos:
    print("=" * 60, f.name)

    with open(f, encoding="latin-1") as fh:
        header = fh.readline()
    sep = ";" if header.count(";") > header.count(",") else ","
    cols = [c.strip('"') for c in header.strip().split(sep)]

    faltando = [c for c in NEEDED if c not in cols]
    print("Colunas totais:", len(cols), "| Faltando:", faltando or "nenhuma")
    if faltando:
        continue

    total = fem = agress = 0
    raca, anos = {}, {}
    amostra_data = None

    for ch in pd.read_csv(f, sep=sep, usecols=NEEDED, dtype=str,
                          chunksize=200_000, encoding="latin-1"):
        total += len(ch)
        mulher = ch[ch.SEXO == "2"]
        fem += len(mulher)
        ag = mulher[mulher.CAUSABAS.str[:3].between("X85", "Y09")]
        agress += len(ag)
        for k, v in ag.RACACOR.fillna("vazio").value_counts().items():
            raca[k] = raca.get(k, 0) + v
        for k, v in ag.DTOBITO.str[-4:].value_counts().items():
            anos[k] = anos.get(k, 0) + v
        if amostra_data is None and len(ag):
            amostra_data = ag.DTOBITO.iloc[0]

    print("Linhas totais:", total)
    print("Mulheres:", fem)
    print("Mulheres com causa X85-Y09:", agress)
    print("RACACOR (agressões):", dict(sorted(raca.items())))
    print("Anos de DTOBITO:", anos)
    print("Exemplo de DTOBITO:", amostra_data)