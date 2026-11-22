"""Baixa os microdados do SIM (Mortalidade Geral) do OpenDataSUS para data/sim/.

Uso:
    python etl/extract_sim.py                 -> anos padrão (2015 a 2024)
    python etl/extract_sim.py 2022            -> só 2022
    python etl/extract_sim.py 2018 2024       -> intervalo 2018..2024

Os arquivos ficam compactados (.zip); o transform_sim.py lê o zip direto.
Obs.: 2025 é preliminar e tem outro nome de arquivo no portal; não está incluído.
"""
import sys
import time
import zipfile
from pathlib import Path

import requests

URL = ("https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/SIM/csv/"
       "Mortalidade_Geral_{ano}_csv.zip")
# 2015 = ano da Lei do Feminicídio (Lei 13.104/2015); 2024 = último ano consolidado
ANOS_PADRAO = range(2015, 2025)
OUT = Path(__file__).resolve().parent.parent / "data" / "sim"
OUT.mkdir(parents=True, exist_ok=True)


def anos_pedidos():
    args = [int(a) for a in sys.argv[1:]]
    if not args:
        return list(ANOS_PADRAO)
    if len(args) == 1:
        return args
    if len(args) == 2:
        return list(range(min(args), max(args) + 1))
    raise SystemExit("Uso: python etl/extract_sim.py [ano] | [ano_inicial ano_final]")


def baixar(ano, tentativas=3):
    destino = OUT / f"Mortalidade_Geral_{ano}_csv.zip"
    if destino.exists() and zipfile.is_zipfile(destino):
        print(f"{ano}: já existe ({destino.stat().st_size / 1e6:.0f} MB), pulando")
        return True
    parcial = destino.with_suffix(".part")   # só vira .zip quando completar
    url = URL.format(ano=ano)

    for n in range(1, tentativas + 1):
        try:
            with requests.get(url, stream=True, timeout=(30, 300)) as r:
                if r.status_code == 404:
                    print(f"{ano}: não encontrado no portal ({url})")
                    return False
                r.raise_for_status()
                total = int(r.headers.get("content-length", 0))
                baixado = 0
                with open(parcial, "wb") as fh:
                    for bloco in r.iter_content(chunk_size=1 << 20):  # 1 MB
                        fh.write(bloco)
                        baixado += len(bloco)
                        if total:
                            print(f"\r{ano}: {baixado / total:6.1%} de "
                                  f"{total / 1e6:.0f} MB", end="", flush=True)
            print()
            if not zipfile.is_zipfile(parcial):
                raise ValueError("o arquivo baixado não é um zip válido")
            parcial.replace(destino)
            print(f"{ano}: ok -> {destino.name}")
            return True
        except (requests.RequestException, ValueError) as e:
            print(f"\n{ano}: tentativa {n} falhou: {e}")
            if n < tentativas:
                time.sleep(5 * n)
    parcial.unlink(missing_ok=True)
    return False


if __name__ == "__main__":
    falhas = [a for a in anos_pedidos() if not baixar(a)]
    if falhas:
        raise SystemExit(f"Falharam: {falhas}")
    print("Todos os arquivos estão em", OUT)
