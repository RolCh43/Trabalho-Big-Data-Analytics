import json
import requests
from pathlib import Path

ANOS = [2010, 2022]
URL = ("https://apisidra.ibge.gov.br/values/t/9606/n3/all/v/allxp"
       "/p/2022/c86/all/c2/5/c287/all")

OUT = Path(__file__).resolve().parent.parent / "data" / "ibge_raw.json"
OUT.parent.mkdir(exist_ok=True)

r = requests.get(URL, timeout=180)
r.raise_for_status()
dados = r.json()
OUT.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")

cab, linhas = None, []
for ano in ANOS:
    r = requests.get(URL.format(ano=ano), timeout=180)
    r.raise_for_status()
    dados = r.json()
    cab = cab or dados[0]
    linhas += dados[1:]
    print(f"{ano}: {len(dados) - 1} linhas")

OUT.write_text(json.dumps([cab] + linhas, ensure_ascii=False), encoding="utf-8")

print("Linhas de dados:", len(linhas))
print("Cabeçalho:", cab)
print("Exemplo:", linhas[0])

for k, nome in cab.items():
    if k.endswith("N") and k.startswith("D"):
        cod = k[:-1] + "C"
        vistos = sorted({(l[cod], l[k]) for l in linhas})
        print(f"\n{nome}: {len(vistos)} categorias")
        for c, n in vistos[:15]:
            print("  ", c, "|", n)
        if len(vistos) > 15:
            print("   ...")
