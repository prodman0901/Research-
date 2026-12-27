"""Interactive dashboard:  streamlit run app.py     (needs only data/clean/*.csv + config.py; no API, no Claude)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src")); sys.path.insert(0, os.path.dirname(__file__))
import pandas as pd, numpy as np, plotly.express as px, streamlit as st
import config as C
CL = os.path.join(os.path.dirname(__file__), "data", "clean"); OUT = os.path.join(os.path.dirname(__file__), "out")
st.set_page_config(page_title="India FTA Net Savings", layout="wide")
m = pd.read_csv(f"{CL}/product_level_savings.csv", dtype={"hs6": str}); ua = pd.read_csv(f"{CL}/utilisation_anchors.csv")
st.title("India FTA Net Savings - pilot (UAE CEPA, Australia ECTA)")
st.caption(f"Trade year {C.TRADE_YEAR}. THEORETICAL savings assume goods qualify for origin; realised = official/proxy utilisation anchors only. EU not in force; UK CETA in force 15 Jul 2026 (not applicable to {C.TRADE_YEAR}).")
with st.sidebar:
    cost = st.slider("Compliance cost (% of preferential trade value) - scenario", 0.0, 2.0, C.COMPLIANCE_COST_PCT_SCENARIOS["base"], 0.05)
    excl = st.checkbox("Exclude ch.27 & ch.71 (free-zone-prone)", False)
    dest = st.multiselect("Markets", ["UAE", "AUS"], ["UAE", "AUS"])
    st.markdown("**Utilisation override**"); ov = {d: st.slider(f"{d} utilisation", 0.0, 1.0, float(ua.set_index('destination').rate[d]), 0.01) for d in ["UAE", "AUS"]}
d = m[m.destination.isin(dest) & m.tariff_matched].copy()
if excl: d = d[~d.hs6.str[:2].isin(["27", "71"])]
d["cost"] = np.where(d.gross_tariff_opportunity_usd > 0, d.value_usd * cost / 100, 0); d["net"] = d.gross_tariff_opportunity_usd - d.cost
d["util"] = d.destination.map(ov); d["realised"] = d.gross_tariff_opportunity_usd * d.util; d["uncaptured"] = d.gross_tariff_opportunity_usd * (1 - d.util)
d["uncaptured_net"] = np.where(d.gross_tariff_opportunity_usd > 0, d.uncaptured - d.value_usd * (1 - d.util) * cost / 100, 0)
t1, t2, t3, t4, t5, t6 = st.tabs(["1 National", "2 Country", "3 Product", "4 Sector", "5 Uncaptured", "Data quality"])
M = 1e6
with t1:
    c = st.columns(5); c[0].metric("Exports covered ($m)", f"{d.value_usd.sum()/M:,.0f}"); c[1].metric("Pref-available exports ($m)", f"{d[d.gross_tariff_opportunity_usd>0].value_usd.sum()/M:,.0f}")
    c[2].metric("Gross (theoretical) $m", f"{d.gross_tariff_opportunity_usd.sum()/M:,.0f}"); c[3].metric("Net $m", f"{d.net.sum()/M:,.0f}"); c[4].metric("Uncaptured gross $m", f"{d.uncaptured.sum()/M:,.0f}")
    st.write(f"Anchor-implied realised: ${d.realised.sum()/M:,.0f}m. Coverage of tariff rates: {100*d.value_usd.sum()/m[m.destination.isin(dest)].value_usd.sum():.1f}% of export value. Origin eligibility: UNVERIFIED.")
with t2:
    g = d.groupby("destination").agg(exports=("value_usd", "sum"), gross=("gross_tariff_opportunity_usd", "sum"), net=("net", "sum"), realised=("realised", "sum"), uncaptured=("uncaptured", "sum")).div(M).reset_index()
    st.dataframe(g.round(1)); st.plotly_chart(px.bar(g, x="destination", y=["gross", "net", "realised", "uncaptured"], barmode="group"), width="stretch")
with t3:
    q = st.text_input("Filter product text / HS6"); p = d[d["product"].str.contains(q, case=False, na=False) | d.hs6.str.startswith(q)] if q else d
    cols = ["destination", "hs6", "product", "sector", "value_usd", "mfn_rate_pct", "pref_rate_pct", "gross_tariff_opportunity_usd", "cost", "net", "origin_eligibility", "pref_basis", "source_url"]
    st.dataframe(p.sort_values("net", ascending=False)[cols].head(1000)); st.download_button("Download CSV", p[cols].to_csv(index=False), "products.csv")
with t4:
    s = d.groupby("sector").agg(exports=("value_usd", "sum"), gross=("gross_tariff_opportunity_usd", "sum"), net=("net", "sum"), uncaptured=("uncaptured", "sum")).div(M).reset_index().sort_values("gross", ascending=False)
    st.plotly_chart(px.bar(s, x="sector", y=["gross", "net", "uncaptured"], barmode="group"), width="stretch"); st.dataframe(s.round(1))
with t5:
    u = d[d.gross_tariff_opportunity_usd > 0].sort_values("uncaptured_net", ascending=False)
    st.write("Lines ranked by anchor-based uncaptured net opportunity. Product-level utilisation and origin-rule blockage are NOT available publicly - not shown rather than invented.")
    st.dataframe(u[["destination", "hs6", "product", "value_usd", "mfn_rate_pct", "pref_rate_pct", "uncaptured_net"]].head(300))
    st.write("Lines where cost > saving at this cost level:", int(((d.gross_tariff_opportunity_usd > 0) & (d.net <= 0)).sum()))
with t6:
    st.markdown(open(f"{OUT}/data_quality_report.md").read() if os.path.exists(f"{OUT}/data_quality_report.md") else "run run_all.sh")
