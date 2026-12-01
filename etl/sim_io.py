"""Funções de leitura do SIM usadas por inspect_sim.py e transform_sim.py.

Aceita o .zip baixado do OpenDataSUS (lido direto, sem descompactar)
ou um .csv já extraído.
"""
import zipfile
from contextlib import contextmanager
from pathlib import Path

import pandas as pd

NEEDED = ["DTOBITO", "SEXO", "RACACOR", "CAUSABAS", "CODMUNRES", "IDADE"]


def arquivos_sim(pasta: Path):
    """Lista os arquivos do SIM (.csv ou .zip) dentro da pasta, em ordem."""
    return sorted(p for p in pasta.rglob("*")
                  if p.is_file() and p.suffix.lower() in (".csv", ".zip"))


@contextmanager
def abrir(path: Path):
    """Abre o CSV em modo binário, mesmo que ele esteja dentro de um .zip."""
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as zf:
            csvs = [m for m in zf.namelist() if m.lower().endswith(".csv")]
            if not csvs:
                raise ValueError(f"{path.name}: o zip não contém nenhum CSV")
            with zf.open(csvs[0]) as fh:
                yield fh
    else:
        with open(path, "rb") as fh:
            yield fh


def cabecalho(path: Path):
    """Detecta o separador (; ou ,) e devolve (sep, lista de colunas)."""
    with abrir(path) as fh:
        h = fh.readline().decode("latin-1").lstrip("\ufeffï»¿")
    sep = ";" if h.count(";") > h.count(",") else ","
    cols = [c.strip().strip('"') for c in h.strip().split(sep)]
    return sep, cols


def ler_chunks(path: Path, usecols=NEEDED, chunksize=200_000):
    """Lê em pedaços (chunking), só as colunas necessárias, tudo como texto."""
    sep, _ = cabecalho(path)
    with abrir(path) as fh:
        yield from pd.read_csv(fh, sep=sep, usecols=usecols, dtype=str,
                               chunksize=chunksize, encoding="latin-1")
