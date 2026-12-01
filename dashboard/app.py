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
    "Negra": "#7B1FA2", "Não negra": "#78909C", "Branca/Amarela": "#90A4AE",
    "Preta": "#4A148C", "Parda": "#9C27B0", "Branca": "#B0BEC5",
    "Amarela": "#FFB300", "Indígena": "#2E7D32",
}
FAIXAS = ["0-14", "15-24", "25-34", "35-44", "45-59", "60+"]
# opção do usuário -> (coluna da view, grupo de referência da razão)
AGRUPAMENTOS = {
    "Negra × Não negra (padrão Atlas da Violência)": ("grupo", "Não negra"),
    "Negra × Indígena × Branca/Amarela": ("grupo3", "Branca/Amarela"),
    "5 categorias (IBGE)": ("raca_cor", "Branca"),
}


def conf(chave, padrao=None):
    """Lê do .env/ambiente (local) ou de st.secrets (Streamlit Cloud)."""
    if chave in os.environ:
        return os.environ[chave]
    try:
        return st.secrets[chave]
    except Exception:
        if padrao is None:
            raise
        return padrao


@st.cache_resource
def get_engine():
    url = URL.create(
        "postgresql+psycopg2",
        username=conf("DB_USER"), password=conf("DB_PASSWORD"),
        host=conf("DB_HOST"), port=int(conf("DB_PORT")),
        database=conf("DB_NAME"), query={"sslmode": conf("DB_SSLMODE", "require")},
    )
    return create_engine(url, pool_size=1, max_overflow=0, pool_pre_ping=True)


@st.cache_data(ttl=3600)
def carregar():
    return pd.read_sql("SELECT * FROM vw_taxas", get_engine())


df = carregar()
# Compatibilidade: se o banco ainda foi carregado pelo load.py antigo (sem grupo3),
# esconde a opção em vez de quebrar. Rode o load.py novo para habilitá-la.
AGRUPAMENTOS = {k: v for k, v in AGRUPAMENTOS.items() if v[0] in df.columns}

# ---------------- Filtros ----------------
st.sidebar.header("Filtros")
anos_disp = sorted(df.ano.unique().tolist())
anos = st.sidebar.multiselect("Ano", anos_disp, default=[anos_disp[-1]])  # ano mais recente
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
agrup = st.sidebar.radio("Raça/cor nos gráficos", list(AGRUPAMENTOS))
nivel = st.sidebar.radio("Detalhar por (drill-down)",
                         ["Região", "UF", "Faixa etária"])
GCOL, REF = AGRUPAMENTOS[agrup]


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


def taxa_de(d):
    pop = d["populacao"].sum()
    return d["obitos"].sum() / pop * 100_000 if pop > 0 else None


base = df[df.regiao.isin(regioes) & df.uf_nome.isin(ufs)
          & df.faixa_etaria.isin(faixas) & df.raca_cor.isin(racas)]
f = base[base.ano.isin(anos)]

st.title("Homicídios de mulheres: disparidade entre negras e não negras")
st.caption("ODS 5 e 18 · Fonte: SIM/DataSUS (óbitos por agressão, CID-10 X85-Y09) "
           "e Censos 2010/2022 do IBGE (população)")

if f.empty:
    st.warning("Nenhum dado para os filtros escolhidos.")
    st.stop()

tn = taxa_de(f[f.grupo == "Negra"])
tnn = taxa_de(f[f.grupo == "Não negra"])
indig = f[f.raca_cor == "Indígena"]
tind = taxa_de(indig)
total = int(f["obitos"].sum())
neg = int(f.loc[f.grupo == "Negra", "obitos"].sum())

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Taxa · mulheres negras (por 100 mil)", f"{tn:.2f}" if tn is not None else "—")
c2.metric("Taxa · mulheres não negras (por 100 mil)", f"{tnn:.2f}" if tnn is not None else "—")
c3.metric("Razão negra / não negra", f"{tn / tnn:.2f}x" if tn is not None and tnn else "—")
c4.metric("Taxa · mulheres indígenas (por 100 mil)", f"{tind:.2f}" if tind is not None else "—")
if tind is not None and indig["obitos"].sum() < 20:
    c4.caption(f"⚠ só {int(indig['obitos'].sum())} óbitos: taxa instável; "
               "selecione mais anos ou uma região inteira")
c5.metric("Óbitos no filtro", f"{total:,}".replace(",", "."))
if total:
    c5.caption(f"{neg / total * 100:.0f}% são de mulheres negras")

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
    "KPIs: Negra = preta + parda; Não negra = branca + amarela + indígena (padrão IBGE/"
    "Atlas da Violência); a taxa de indígenas aparece separada. Limitações: homicídio de "
    "mulheres (X85-Y09) é uma aproximação de feminicídio; população estimada por "
    "interpolação geométrica entre os Censos 2010 e 2022 (extrapolada após 2022); "
    "óbitos com raça/cor ignorada ou sem idade ficam de fora; taxas brutas, sem "
    "padronização por idade; no SIM a raça/cor é informada por terceiros, o que tende a "
    "subcontar indígenas.")
