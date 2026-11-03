import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=True)
st.set_page_config(page_title="Letalidade de mulheres por raça/cor", layout="wide")

CORES = {
    "Negra": "#7B1FA2", "Não negra": "#78909C",
    "Preta": "#4A148C", "Parda": "#9C27B0", "Branca": "#90A4AE",
    "Amarela": "#FFB300", "Indígena": "#2E7D32",
}
FAIXAS = ["0-14", "15-24", "25-34", "35-44", "45-59", "60+"]


def conf(chave):
    if chave in os.environ:
        return os.environ[chave]
    return st.secrets[chave]


@st.cache_resource
def get_engine():
    url = URL.create(
        "postgresql+psycopg2",
        username=conf("DB_USER"), password=conf("DB_PASSWORD"),
        host=conf("DB_HOST"), port=int(conf("DB_PORT")),
        database=conf("DB_NAME"), query={"sslmode": "require"},
    )
    return create_engine(url, pool_size=1, max_overflow=0, pool_pre_ping=True)


@st.cache_data(ttl=3600)
def carregar():
    return pd.read_sql("SELECT * FROM vw_taxas", get_engine())


df = carregar()

# ---------------- Filtros ----------------
st.sidebar.header("Filtros")
anos = st.sidebar.multiselect("Ano", sorted(df.ano.unique()), default=[2022])
regioes = st.sidebar.multiselect(
    "Região", sorted(df.regiao.unique()), default=sorted(df.regiao.unique()))
ufs_disp = sorted(df[df.regiao.isin(regioes)].uf_nome.unique())
ufs = st.sidebar.multiselect("Estado (UF)", ufs_disp, default=ufs_disp)
faixas = st.sidebar.multiselect("Faixa etária", FAIXAS, default=FAIXAS)
racas = st.sidebar.multiselect(
    "Raça/cor", sorted(df.raca_cor.unique()), default=sorted(df.raca_cor.unique()))
st.sidebar.caption("Todos os dados são de mulheres (sexo feminino).")

st.sidebar.header("Visualização")
m = st.sidebar.radio(
    "Métrica",
    ["Taxa por 100 mil", "Óbitos (contagem)", "Razão vs. grupo de referência"])
agrup = st.sidebar.radio("Raça/cor nos gráficos",
                         ["Negra × Não negra", "5 categorias (IBGE)"])
nivel = st.sidebar.radio("Detalhar por (drill-down)",
                         ["Região", "UF", "Faixa etária"])
GCOL = "grupo" if agrup.startswith("Negra") else "raca_cor"
REF = "Não negra" if GCOL == "grupo" else "Branca"


def agrega(d, por):
    g = d.groupby(por + [GCOL], as_index=False)[["obitos", "populacao"]].sum()
    g["taxa"] = g["obitos"] / g["populacao"] * 100_000
    return g.rename(columns={GCOL: "grupo"})


def metrica(d, por, metrica_sel):
    g = agrega(d, por)
    if metrica_sel.startswith("Razão"):
        p = g.pivot_table(index=por, columns="grupo", values="taxa").reset_index()
        p.columns.name = None
        cats = [c for c in p.columns if c not in por and c != REF]
        if REF not in p.columns or not cats:
            return pd.DataFrame(columns=por + ["grupo", "valor"])
        out = p.melt(id_vars=por + [REF], value_vars=cats,
                     var_name="grupo", value_name="taxa_cat")
        out["valor"] = out["taxa_cat"] / out[REF]
        return out[por + ["grupo", "valor"]].dropna()
    col = "taxa" if metrica_sel.startswith("Taxa") else "obitos"
    return g.rename(columns={col: "valor"})[por + ["grupo", "valor"]]


base = df[df.regiao.isin(regioes) & df.uf_nome.isin(ufs)
          & df.faixa_etaria.isin(faixas) & df.raca_cor.isin(racas)]
f = base[base.ano.isin(anos)]

st.title("Homicídios de mulheres: disparidade entre negras e não negras")
st.caption("ODS 5 e 18 · Fonte: SIM/DataSUS (óbitos por agressão, CID-10 X85-Y09) "
           "e Censo 2022/IBGE (população)")

if f.empty:
    st.warning("Nenhum dado para os filtros escolhidos.")
    st.stop()

t = f.groupby("grupo")[["obitos", "populacao"]].sum()


def taxa(grupo):
    if grupo in t.index and t.loc[grupo, "populacao"] > 0:
        return t.loc[grupo, "obitos"] / t.loc[grupo, "populacao"] * 100_000
    return None


tn, tnn = taxa("Negra"), taxa("Não negra")
total = int(t["obitos"].sum())
pct_neg = (t.loc["Negra", "obitos"] / total * 100) if "Negra" in t.index and total else None

c1, c2, c3, c4 = st.columns(4)
c1.metric("Taxa · mulheres negras (por 100 mil)",
          f"{tn:.2f}" if tn is not None else "—")
c2.metric("Taxa · mulheres não negras (por 100 mil)",
          f"{tnn:.2f}" if tnn is not None else "—")
c3.metric("Razão negra / não negra",
          f"{tn / tnn:.2f}x" if tn is not None and tnn else "—")
c4.metric("Óbitos no filtro", f"{total:,}".replace(",", "."))
if pct_neg is not None:
    c4.caption(f"{pct_neg:.0f}% são de mulheres negras")

razao = m.startswith("Razão")
rotulo = f"Razão vs. {REF}" if razao else m

st.subheader(f"Evolução anual · {rotulo}")
ev = metrica(base, ["ano"], m)
if ev.empty:
    st.info("Sem dados para esta combinação (a razão precisa do grupo de referência "
            f"'{REF}' selecionado em Raça/cor).")
else:
    fig = px.line(ev, x="ano", y="valor", color="grupo", markers=True,
                  color_discrete_map=CORES,
                  labels={"ano": "Ano", "valor": rotulo, "grupo": "Grupo"})
    fig.update_xaxes(type="category")
    if razao:
        fig.add_hline(y=1, line_dash="dot", annotation_text="paridade (1,0)")
    st.plotly_chart(fig)

st.subheader(f"Detalhamento por {nivel.lower()} · {rotulo}")
col = {"Região": "regiao", "UF": "uf_nome", "Faixa etária": "faixa_etaria"}[nivel]
dd = metrica(f, [col], m)
if dd.empty:
    st.info("Sem dados para esta combinação.")
else:
    ordem = {col: FAIXAS} if col == "faixa_etaria" else {}
    fig2 = px.bar(dd, x=col, y="valor", color="grupo", barmode="group",
                  color_discrete_map=CORES, category_orders=ordem,
                  labels={"valor": rotulo, col: nivel, "grupo": "Grupo"})
    if razao:
        fig2.add_hline(y=1, line_dash="dot")
    st.plotly_chart(fig2)

with st.expander("Ver dados agregados"):
    st.dataframe(agrega(f, [col]))

st.caption(
    "KPIs usam sempre Negra (preta + parda) × Não negra (branca + amarela + indígena), "
    "respeitando o filtro de Raça/cor. Limitações: homicídio de mulheres (X85-Y09) é uma "
    "aproximação de feminicídio; as taxas usam a população do Censo 2022 em todos os "
    "anos (2022 é o ano mais confiável); óbitos com raça/cor ignorada ou sem idade ficam "
    "de fora; taxas brutas, sem padronização por idade.")