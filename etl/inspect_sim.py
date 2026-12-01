from pathlib import Path

from sim_io import NEEDED, arquivos_sim, cabecalho, ler_chunks

DATA = Path(__file__).resolve().parent.parent / "data" / "sim"

arquivos = arquivos_sim(DATA)
print("Pasta:", DATA)
print("Arquivos encontrados:", [a.name for a in arquivos] or "NENHUM")

for f in arquivos:
    print("=" * 60, f.name)
    sep, cols = cabecalho(f)
    faltando = [c for c in NEEDED if c not in cols]
    print("Separador:", repr(sep), "| Colunas totais:", len(cols),
          "| Faltando:", faltando or "nenhuma")
    if faltando:
        continue

    total = fem = agress = 0
    raca, anos = {}, {}
    amostra_data = None

    for ch in ler_chunks(f):
        total += len(ch)
        mulher = ch[ch.SEXO == "2"]
        fem += len(mulher)
        ag = mulher[mulher.CAUSABAS.str[:3].between("X85", "Y09")]
        agress += len(ag)
        for k, v in ag.RACACOR.fillna("vazio").value_counts().items():
            raca[k] = raca.get(k, 0) + v
        for k, v in ag.DTOBITO.str[-4:].value_counts().items():
            anos[k] = anos.get(k, 0) + v
        if amostra_data is None and ag.DTOBITO.notna().any():
            amostra_data = ag.DTOBITO.dropna().iloc[0]

    print("Linhas totais:", total)
    print("Mulheres:", fem)
    print("Mulheres com causa X85-Y09:", agress)
    print("RACACOR (agressões):", dict(sorted(raca.items())))
    print("Anos de DTOBITO:", anos)
    print("Exemplo de DTOBITO:", amostra_data)
