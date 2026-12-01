import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env", override=True)
engine = create_engine(URL.create(
    "postgresql+psycopg2", username=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"], host=os.environ["DB_HOST"],
    port=int(os.environ["DB_PORT"]), database=os.environ["DB_NAME"],
    query={"sslmode": os.environ.get("DB_SSLMODE", "require")}))

CHECKS = {
"1. Óbitos no fato x na view (fora_da_view deve ser igual a ignorados)": """
    SELECT f.ano, f.total AS no_fato, COALESCE(v.total,0) AS na_view,
           f.total - COALESCE(v.total,0) AS fora_da_view,
           COALESCE(i.ign,0) AS ignorados
    FROM (SELECT ano, SUM(obitos) total FROM fato_obitos GROUP BY ano) f
    LEFT JOIN (SELECT ano, SUM(obitos) total FROM vw_taxas GROUP BY ano) v USING (ano)
    LEFT JOIN (SELECT ano, SUM(obitos) ign FROM fato_obitos
               WHERE raca_cor = 'Ignorado' GROUP BY ano) i USING (ano)
    ORDER BY ano""",
"2. Óbitos sem população do mesmo ano/UF/raça/faixa, exceto Ignorado (esperado: 0)": """
    SELECT COUNT(*) AS celulas FROM fato_obitos o
    LEFT JOIN fato_populacao p USING (ano, uf_cod, raca_cor, faixa_etaria)
    WHERE p.populacao IS NULL AND o.raca_cor <> 'Ignorado'""",
"3. Células com óbitos > população (esperado: 0)": """
    SELECT COUNT(*) AS celulas FROM vw_taxas WHERE obitos > populacao""",
"4. Células sem óbito e células pequenas (1 a 4 óbitos), por ano": """
    SELECT ano, COUNT(*) AS celulas,
           COUNT(*) FILTER (WHERE obitos = 0) AS zero_obitos,
           COUNT(*) FILTER (WHERE obitos BETWEEN 1 AND 4) AS pequenas
    FROM vw_taxas GROUP BY ano ORDER BY ano""",
"5. População 2022 das 5 raças (IBGE: 104.543.549)": """
    SELECT SUM(populacao) AS total FROM fato_populacao WHERE ano = 2022""",
"6. População feminina por ano e origem da estimativa (deve variar suavemente)": """
    SELECT ano, fonte_pop, SUM(populacao) AS total
    FROM fato_populacao GROUP BY ano, fonte_pop ORDER BY ano""",
}

for titulo, sql in CHECKS.items():
    print("\n" + titulo)
    print(pd.read_sql(sql, engine).to_string(index=False))
