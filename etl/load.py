import json
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
load_dotenv(ROOT / ".env", override=True)

engine = create_engine(URL.create(
    "postgresql+psycopg2",
    username=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    host=os.environ["DB_HOST"],
    port=int(os.environ["DB_PORT"]),
    database=os.environ["DB_NAME"],
    query={"sslmode": os.environ.get("DB_SSLMODE", "require")},
))

DDL = """
DROP VIEW IF EXISTS vw_taxas;
DROP TABLE IF EXISTS fato_obitos, fato_populacao,
                     dim_uf, dim_raca, dim_faixa_etaria CASCADE;

CREATE TABLE dim_uf (
    uf_cod  CHAR(2) PRIMARY KEY,
    uf_nome TEXT NOT NULL,
    regiao  TEXT NOT NULL
);
CREATE TABLE dim_raca (
    raca_cor TEXT PRIMARY KEY,
    grupo    TEXT NOT NULL,      -- Negra / Não negra (padrão IBGE / Atlas da Violência)
    grupo3   TEXT NOT NULL       -- Negra / Indígena / Branca/Amarela
);
CREATE TABLE dim_faixa_etaria (
    faixa_etaria TEXT PRIMARY KEY,
    ordem        SMALLINT NOT NULL
);
CREATE TABLE fato_populacao (
    ano          SMALLINT,
    uf_cod       CHAR(2) REFERENCES dim_uf,
    raca_cor     TEXT REFERENCES dim_raca,
    faixa_etaria TEXT REFERENCES dim_faixa_etaria,
    populacao    INTEGER NOT NULL,
    fonte_pop    TEXT NOT NULL,  -- Censo / Interpolada / Extrapolada
    PRIMARY KEY (ano, uf_cod, raca_cor, faixa_etaria)
);
CREATE TABLE fato_obitos (
    ano          SMALLINT,
    uf_cod       CHAR(2) REFERENCES dim_uf,
    raca_cor     TEXT REFERENCES dim_raca,
    faixa_etaria TEXT REFERENCES dim_faixa_etaria,
    obitos       INTEGER NOT NULL,
    PRIMARY KEY (ano, uf_cod, raca_cor, faixa_etaria)
);

-- Cada óbito é ligado à população DO MESMO ANO
CREATE VIEW vw_taxas AS
SELECT p.ano, p.uf_cod, u.uf_nome, u.regiao,
       p.raca_cor, r.grupo, r.grupo3, p.faixa_etaria, f.ordem AS faixa_ordem,
       p.populacao, p.fonte_pop, COALESCE(o.obitos, 0) AS obitos
FROM fato_populacao p
JOIN dim_uf u           ON u.uf_cod = p.uf_cod
JOIN dim_raca r         ON r.raca_cor = p.raca_cor
JOIN dim_faixa_etaria f ON f.faixa_etaria = p.faixa_etaria
LEFT JOIN fato_obitos o ON o.ano = p.ano
                       AND o.uf_cod = p.uf_cod
                       AND o.raca_cor = p.raca_cor
                       AND o.faixa_etaria = p.faixa_etaria
WHERE p.ano IN (SELECT DISTINCT ano FROM fato_obitos);
"""

REGIAO = {"1": "Norte", "2": "Nordeste", "3": "Sudeste", "4": "Sul", "5": "Centro-Oeste"}
GRUPO = {"Preta": "Negra", "Parda": "Negra", "Branca": "Não negra",
         "Amarela": "Não negra", "Indígena": "Não negra", "Ignorado": "Ignorado"}
GRUPO3 = {"Preta": "Negra", "Parda": "Negra", "Indígena": "Indígena",
          "Branca": "Branca/Amarela", "Amarela": "Branca/Amarela", "Ignorado": "Ignorado"}
FAIXAS = ["0-14", "15-24", "25-34", "35-44", "45-59", "60+"]

# --- dimensões ---
raw = json.loads((DATA / "ibge_raw.json").read_text(encoding="utf-8"))[1:]
uf = (pd.DataFrame({"uf_cod": [l["D1C"] for l in raw],
                    "uf_nome": [l["D1N"] for l in raw]})
        .drop_duplicates().sort_values("uf_cod"))
uf["regiao"] = uf.uf_cod.str[0].map(REGIAO)

raca = pd.DataFrame({"raca_cor": list(GRUPO),
                     "grupo": [GRUPO[r] for r in GRUPO],
                     "grupo3": [GRUPO3[r] for r in GRUPO]})
faixa = pd.DataFrame({"faixa_etaria": FAIXAS, "ordem": range(1, len(FAIXAS) + 1)})

# --- fatos ---
obitos = pd.read_parquet(DATA / "sim_agregado.parquet")
pop = pd.read_parquet(DATA / "ibge_populacao.parquet")
for df in (obitos, pop):
    df["uf_cod"] = df["uf_cod"].astype(str)
    df["faixa_etaria"] = df["faixa_etaria"].astype(str)
    df["ano"] = df["ano"].astype(int)

with engine.begin() as conn:
    conn.exec_driver_sql(DDL)
    for nome, df in [("dim_uf", uf), ("dim_raca", raca),
                     ("dim_faixa_etaria", faixa),
                     ("fato_populacao", pop), ("fato_obitos", obitos)]:
        df.to_sql(nome, conn, if_exists="append", index=False,
                  method="multi", chunksize=500)
        print("carregado:", nome, len(df))

# --- verificação ---
with engine.connect() as conn:
    print("tamanho do banco:",
          conn.execute(text("SELECT pg_size_pretty(pg_database_size(current_database()))")).scalar())
    q = text("""SELECT ano, grupo, ROUND(SUM(obitos) * 100000.0 / SUM(populacao), 2) AS taxa
                FROM vw_taxas GROUP BY ano, grupo ORDER BY ano, grupo""")
    print(pd.read_sql(q, conn).pivot(index="ano", columns="grupo", values="taxa"))
