import json
import requests
from pathlib import Path

URL = ("https://apisidra.ibge.gov.br/values/t/9606/n3/all/v/allxp"
       "/p/2022/c86/all/c2/5/c287/all")

OUT = Path(__file__).resolve().parent.parent / "data" / "ibge_raw.json"
OUT.parent.mkdir(exist_ok=True)

r = requests.get(URL, timeout=180)
r.raise_for_status()
dados = r.json()
OUT.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")

# A 1ª linha da API é o cabeçalho (nomes das colunas), não um dado
cab, linhas = dados[0], dados[1:]
print("Linhas de dados:", len(linhas))
print("Cabeçalho:", cab)
print("Exemplo:", linhas[0])

# Mostra as categorias distintas de cada dimensão (nome e código)
for k, nome in cab.items():
    if k.endswith("N") and k.startswith("D"):
        cod = k[:-1] + "C"
        vistos = sorted({(l[cod], l[k]) for l in linhas})
        print(f"\n{nome}: {len(vistos)} categorias")
        for c, n in vistos[:15]:
            print("  ", c, "|", n)
        if len(vistos) > 15:
            print("   ...")