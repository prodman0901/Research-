"""Builds summaries, Excel workbook, data-quality report, static HTML dashboard. Reads only data/clean."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from common import *
import config as C
import pandas as pd, numpy as np
import plotly.express as px, plotly.graph_objects as go
m = pd.read_csv(os.path.join(CLEAN, "product_level_savings.csv"), dtype={"hs6": str})
tl = pd.read_csv(os.path.join(CLEAN, "tariff_lines_all.csv"), dtype={"hs8": str, "hs6": str})
ua = pd.read_csv(os.path.join(CLEAN, "utilisation_anchors.csv"))
val = pd.read_csv(os.path.join(OUT, "validation_results.csv"))
M = 1e6
FZ = ("27", "71")   # chapters whose UAE-bound trade is commonly re-exported/bonded/free-zone: duty may not actually be paid (sensitivity only)
m["freezone_prone"] = m.hs6.str[:2].isin(FZ)

def summ(g):
    mt = g[g.tariff_matched]
    return pd.Series(dict(
        exports_usd_m=g.value_usd.sum()/M, matched_exports_usd_m=mt.value_usd.sum()/M, tariff_coverage_pct=100*mt.value_usd.sum()/g.value_usd.sum(),
        pref_available_exports_usd_m=mt[mt.gross_tariff_opportunity_usd > 0].value_usd.sum()/M,
        baseline_duty_usd_m=mt.baseline_duty_usd.sum()/M, gross_savings_usd_m=mt.gross_tariff_opportunity_usd.sum()/M,
        net_low_usd_m=mt.net_potential_low_usd.sum()/M, net_base_usd_m=mt.net_potential_base_usd.sum()/M, net_high_usd_m=mt.net_potential_high_usd.sum()/M,
        realised_gross_anchor_usd_m=mt.realised_gross_usd.sum()/M, uncaptured_gross_usd_m=mt.uncaptured_gross_usd.sum()/M, uncaptured_net_base_usd_m=mt.uncaptured_net_base_usd.sum()/M,
        avg_tariff_diff_pp=(100*mt.gross_tariff_opportunity_usd.sum()/mt.duty_base_usd.sum()) if mt.duty_base_usd.sum() else np.nan))
country = m.groupby("destination").apply(summ).reset_index()
country = country.merge(ua[["destination", "rate", "anchor_type"]].rename(columns={"rate": "utilisation_anchor", "anchor_type": "utilisation_anchor_type"}), on="destination")
country["agreement"] = country.destination.map({k: v["name"] for k, v in C.AGREEMENTS.items()})
country = country.sort_values("net_base_usd_m", ascending=False)
nat = summ(m); nat_ex = summ(m[~m.freezone_prone])
national = pd.DataFrame({"all_goods": nat, "excl_ch27_ch71_sensitivity": nat_ex}).reset_index().rename(columns={"index": "metric"})
sector = m.groupby(["sector", "destination"]).apply(summ).reset_index().sort_values("gross_savings_usd_m", ascending=False)
sector_all = m.groupby("sector").apply(summ).reset_index().sort_values("gross_savings_usd_m", ascending=False)
cols = ["destination","hs6","product","sector","value_usd","mfn_rate_pct","pref_rate_pct","offer_codes","flags","gross_tariff_opportunity_usd",
        "compliance_cost_base_usd","net_potential_base_usd","origin_eligibility","origin_class","origin_rule_text","tariff_matched","concordance_applied","pref_basis","mfn_source","source_url","trade_source_url","formula"]
product = m[cols].copy(); product["tariff_diff_pp"] = product.mfn_rate_pct - product.pref_rate_pct
product = product.sort_values("net_potential_base_usd", ascending=False)
origin_tbl = m[m.tariff_matched].groupby(["destination", "origin_class"]).agg(lines=("hs6", "count"), exports_usd_m=("value_usd", lambda x: x.sum()/M), gross_usd_m=("gross_tariff_opportunity_usd", lambda x: x.sum()/M), uncaptured_net_base_usd_m=("uncaptured_net_base_usd", lambda x: x.sum()/M)).reset_index().sort_values(["destination", "gross_usd_m"], ascending=[True, False])
READ = {"tariff_shift_plus_low_VA(<=10%)": "Low hurdle: tariff shift + 3.5-7% value-add (gold jewellery, diamonds)", "tariff_shift_plus_VA(<=40%)": "Standard manufactured goods: tariff shift + 40% value-add; depends on each firm's imported-input share", "tariff_shift_plus_VA(>40%)": "Higher hurdle: 45% value-add (vehicles, aluminium)", "wholly_obtained": "Raw/agri goods: qualify if grown/produced in India", "special_process": "Certified bars / melt-and-pour rules", "tariff_shift_only": "Tariff shift only", "ecta_general_rule_or_unretrieved_PSR": "ECTA Annex 4B not retrieved: general rule CTSH + 35% QVC applies to unlisted lines; listed lines unknown"}
origin_tbl["reading"] = origin_tbl.origin_class.map(READ)
# Dashboard 5 buckets
HARD = ["tariff_shift_plus_VA(>40%)", "special_process"]
mt = m[m.tariff_matched]
unc = mt[mt.gross_tariff_opportunity_usd > 0].sort_values("uncaptured_net_base_usd", ascending=False)
bucket = pd.DataFrame([
  dict(bucket="Large tariff differential (>=5pp) & export value >= USD 10m", lines=int(((mt.mfn_rate_pct-mt.pref_rate_pct>=5)&(mt.value_usd>=1e7)).sum()), export_usd_m=mt[(mt.mfn_rate_pct-mt.pref_rate_pct>=5)&(mt.value_usd>=1e7)].value_usd.sum()/M, gross_usd_m=mt[(mt.mfn_rate_pct-mt.pref_rate_pct>=5)&(mt.value_usd>=1e7)].gross_tariff_opportunity_usd.sum()/M),
  dict(bucket="Preference exists, but net <= 0 at base cost (compliance cost outweighs saving)", lines=int(((mt.gross_tariff_opportunity_usd>0)&(mt.net_potential_base_usd<=0)).sum()), export_usd_m=mt[(mt.gross_tariff_opportunity_usd>0)&(mt.net_potential_base_usd<=0)].value_usd.sum()/M, gross_usd_m=mt[(mt.gross_tariff_opportunity_usd>0)&(mt.net_potential_base_usd<=0)].gross_tariff_opportunity_usd.sum()/M),
  dict(bucket="No preference available (excluded / special / prohibited UAE lines)", lines=int(mt["flags"].fillna("").str.contains("excluded|prohibited").sum()), export_usd_m=mt[mt["flags"].fillna("").str.contains("excluded|prohibited")].value_usd.sum()/M, gross_usd_m=0.0),
  dict(bucket="Tariff unmatched (HS mismatch, specific/compound duty, or no schedule line) - UNQUANTIFIED", lines=int((~m.tariff_matched).sum()), export_usd_m=m[~m.tariff_matched].value_usd.sum()/M, gross_usd_m=np.nan),
  dict(bucket="Higher origin hurdle (UAE: VA >40% or special-process rule)", lines=int(mt.origin_class.isin(HARD).sum()), export_usd_m=mt[mt.origin_class.isin(HARD)].value_usd.sum()/M, gross_usd_m=mt[mt.origin_class.isin(HARD)].gross_tariff_opportunity_usd.sum()/M),
  dict(bucket="Australia: ECTA product-specific rule unknown (Annex 4B not retrieved)", lines=int((mt.origin_class == "ecta_general_rule_or_unretrieved_PSR").sum()), export_usd_m=mt[mt.origin_class == "ecta_general_rule_or_unretrieved_PSR"].value_usd.sum()/M, gross_usd_m=mt[mt.origin_class == "ecta_general_rule_or_unretrieved_PSR"].gross_tariff_opportunity_usd.sum()/M),
  dict(bucket="Low product-level utilisation", lines=np.nan, export_usd_m=np.nan, gross_usd_m=np.nan)])
bucket["note"] = ["", "", "", "see data_quality_report.md", "Rule known; whether an exporter's inputs satisfy it is not observable", "", "NOT ASSESSABLE: no product-level utilisation published; supply data/manual/utilisation_by_hs.csv"]
# data quality
dq = []
def add(sev, issue, n, detail): dq.append(dict(severity=sev, issue=issue, count=n, detail=detail))
for d, g in m.groupby("destination"):
    um = g[~g.tariff_matched]
    add("HIGH" if um.value_usd.sum()/g.value_usd.sum() > .05 else "MEDIUM", f"{d}: export lines without a usable tariff rate", len(um), f"USD {um.value_usd.sum()/1e9:.2f}bn ({100*um.value_usd.sum()/g.value_usd.sum():.1f}% of exports) not valued; savings understated for these lines")
    add("INFO", f"{d}: lines where HS6 maps to several tariff lines with different rates (simple average used)", int(g.lines_mixed_rates.fillna(False).sum()), "No HS8 export weights available; rate is the unweighted mean of national lines")
add("HIGH", "Origin compliance of actual exporters unverifiable", len(m), "UAE: official PSR parsed (138 of 139 table entries; entry 33, HS 2201/2202 etc., not parsed - falls back to chapter rule). Whether an exporter's inputs meet the tariff-shift/value-add test is not observable, so gross is an upper bound.")
add("HIGH", "ECTA Annex 4B (product-specific rules) NOT retrieved", int((m.destination=="AUS").sum()), "dfat.gov.au unreachable from the build environment; only the general rule (CTSH + 35% QVC for unlisted lines) from the ABF guide is recorded. Put the Annex 4B text in data/raw/roo/ and extend src/origin.py.")
add("HIGH", "Product-level utilisation unavailable", len(m), "Only national anchors exist: AUS 84% (secondary report of Dept of Commerce); UAE ~20% = derived proxy (COO-backed exports / total exports). Numerator verified at PIB 18-Feb-2025. Applied uniformly to all lines; supply data/manual/utilisation_by_hs.csv for product-level.")
add("HIGH", "Compliance costs are scenario parameters, not sourced data", len(C.COMPLIANCE_COST_PCT_SCENARIOS), f"{C.COMPLIANCE_COST_PCT_SCENARIOS} % of preferential trade value (config.py). Replace with surveyed costs when available.")
add("MEDIUM", "UAE MFN baseline is the Annex 2B base rate (Dec 2021)", int((m.destination=="UAE").sum()), "Not re-verified against the current GCC tariff; later GCC amendments may differ")
add("MEDIUM", "UAE duty base is CIF; Comtrade exports are FOB", int((m.destination=="UAE").sum()), f"CIF uplift set to {C.CIF_UPLIFT['UAE']} -> UAE savings slightly understated")
add("INFO", "Australia ECTA preferential rate VERIFIED at source", int((m.destination=="AUS").sum()), "ABF Schedule 10A (Indian originating goods): all rates Free except 260 listed subheadings (alcohol, tobacco, fuels, some steel); ad-valorem exception rates valued, specific duties unvalued. MFN may be lower where India qualifies for developing-country rates (not applied).")
add("MEDIUM", "Free-zone / re-export distortion (UAE)", int(m.freezone_prone.sum()), f"Chapters 27 and 71 are {100*m[m.freezone_prone&(m.destination=='UAE')].value_usd.sum()/m[m.destination=='UAE'].value_usd.sum():.0f}% of UAE-bound exports; much is bonded/free-zone/re-exported where duty is not paid. See sensitivity column excl_ch27_ch71")
add("MEDIUM", "Tariff quotas / specific duties", int(m["flags"].fillna("").str.contains("specific|compound|TR").sum() + (m.offer_codes.fillna("")=="TR").sum()), "AU compound/specific duties and UAE tariff-reduction lines are flagged; not valued")
add("INFO", "HS edition bridge", int(m.concordance_applied.sum()), "Only HS2022 8517.13/8517.14 -> 8517.12 mapped (data/manual/hs_concordance.csv). Other edition mismatches stay unmatched")
add("INFO", "Agreements not in pilot", len(C.NOT_IN_PILOT), "; ".join(f"{k}: {v}" for k, v in C.NOT_IN_PILOT.items()))
add("INFO", "Blocked / unavailable sources", 4, "WITS (Cloudflare 403), MacMap (registration/403), WTO TTD (API key), ITC TradeMap (login). Manual-upload slot: data/manual/")
fails = int((~val.passed).sum()); add("INFO" if fails == 0 else "HIGH", "Automated validation checks failing", fails, f"{len(val)} checks, see out/validation_results.csv")
try:
    ev = pd.read_csv(os.path.join(LOGS, "events.csv")); add("INFO", "Logged download failures (this retrieval)", int((ev.kind == "download_failed").sum()), "logs/events.csv")
except Exception: pass
dq = pd.DataFrame(dq)
# ------- files
with pd.ExcelWriter(os.path.join(OUT, "FTA_savings_workbook.xlsx"), engine="openpyxl") as xw:
    pd.DataFrame({"README": [
      "India FTA Net Savings Pilot - UAE CEPA and Australia ECTA, trade year %d." % C.TRADE_YEAR,
      "Definitions: gross = value*(MFN%-pref%)/100 for lines where the preference exists; ASSUMES goods qualify (origin unverified).",
      "net = gross - compliance cost (scenario % of trade value, config.py; ILLUSTRATIVE). realised = gross x official/proxy utilisation anchor (labelled). uncaptured = gross x (1-anchor).",
      "No shipment-level utilisation is used. EU (signed 16 Dec 2026, not in force) and UK (in force 15 Jul 2026) are excluded for trade year 2025.",
      "Every row in Products carries its source URL, formula and basis. See Data_Quality for caveats; Validation for automated checks."]}).to_excel(xw, sheet_name="README", index=False)
    national.to_excel(xw, sheet_name="National", index=False); country.to_excel(xw, sheet_name="Countries", index=False); sector_all.to_excel(xw, sheet_name="Sectors", index=False)
    sector.to_excel(xw, sheet_name="Sector_by_market", index=False); product.head(5000).to_excel(xw, sheet_name="Products", index=False); bucket.to_excel(xw, sheet_name="Uncaptured_buckets", index=False)
    unc.head(500)[["destination","hs6","product","sector","value_usd","mfn_rate_pct","pref_rate_pct","gross_tariff_opportunity_usd","uncaptured_gross_usd","uncaptured_net_base_usd","realised_rate_anchor","realised_anchor_type"]].to_excel(xw, sheet_name="Top_uncaptured", index=False)
    dq.to_excel(xw, sheet_name="Data_Quality", index=False); origin_tbl.to_excel(xw, sheet_name="Origin_rules", index=False); val.to_excel(xw, sheet_name="Validation", index=False); ua.to_excel(xw, sheet_name="Utilisation_anchors", index=False)
    tl[tl.tariff_flag != "ok"].head(20000).to_excel(xw, sheet_name="Flagged_tariff_lines", index=False)
country.to_csv(os.path.join(OUT, "country_level_savings.csv"), index=False); product.to_csv(os.path.join(OUT, "product_level_opportunities.csv"), index=False)
sector_all.to_csv(os.path.join(OUT, "sector_savings.csv"), index=False); national.to_csv(os.path.join(OUT, "national_summary.csv"), index=False); dq.to_csv(os.path.join(OUT, "data_quality.csv"), index=False)
f = lambda x: f"{x:,.0f}"
md = ["# Data quality & assumptions report", f"Generated {now()} - trade year {C.TRADE_YEAR} - markets: UAE, Australia", "", "## Status of agreements", ""]
for k, v in C.AGREEMENTS.items(): md.append(f"- **{v['name']}** - {v['status']}, in force {v['in_force']} ({v['status_source']})")
md += [f"- **{k}** - {v}" for k, v in C.NOT_IN_PILOT.items()] + ["", "## Issues log", "", "| Severity | Issue | Count | Detail |", "|---|---|---|---|"]
md += [f"| {r.severity} | {r.issue} | {r['count']} | {r.detail} |" for _, r in dq.iterrows()]
md += ["", "## Utilisation anchors used", ""] + [f"- {r.destination}: {r.rate:.1%} ({r.anchor_type}) - {r.basis}. Source: {r.source}. Primary source verified: {r.verified_primary}" for _, r in ua.iterrows()]
md += ["", "## Sources", "- Exports: UN Comtrade API (https://comtradeapi.un.org/), reporter India 699, HS6 annual, FOB", "- UAE tariff: India-UAE CEPA Annex 2B PDF (see data/clean/uae_cepa_schedule.csv source_url)", "- Australia MFN: ABF Customs Tariff Schedule 3 (https://www.abf.gov.au/importing-exporting-and-manufacturing/tariff-classification/current-tariff/schedule-3)", "- Entry into force: DFAT (ECTA), MoET/PwC (CEPA), press/PIB (UK CETA 15 Jul 2026; EU signed 16 Dec 2026)"]
open(os.path.join(OUT, "data_quality_report.md"), "w").write("\n".join(md))
# country report
cr = ["# Country-level savings report", f"Trade year {C.TRADE_YEAR}. USD millions. *Theoretical = assumes origin-qualifying; not realised savings.*", "",
      "| Market | Exports | Tariff coverage | Pref-available exports | Gross (theoretical) | Net (low/base/high) | Realised (anchor-implied) | Uncaptured gross | Utilisation anchor |", "|---|---|---|---|---|---|---|---|---|"]
for _, r in country.iterrows():
    cr.append(f"| {r.agreement} | {f(r.exports_usd_m)} | {r.tariff_coverage_pct:.1f}% | {f(r.pref_available_exports_usd_m)} | {f(r.gross_savings_usd_m)} | {f(r.net_low_usd_m)} / {f(r.net_base_usd_m)} / {f(r.net_high_usd_m)} | {f(r.realised_gross_anchor_usd_m)} | {f(r.uncaptured_gross_usd_m)} | {r.utilisation_anchor:.0%} ({r.utilisation_anchor_type}) |")
cr += ["", "## By origin-rule class (rule text only; firm compliance unverified)", "", origin_tbl.round(1).to_markdown(index=False), "", "## National (pilot markets)", "", national.round(2).to_markdown(index=False)]
open(os.path.join(OUT, "country_level_report.md"), "w").write("\n".join(cr))
# static dashboard (no server needed)
figs = []
figs.append(px.bar(country, x="agreement", y=["gross_savings_usd_m","net_base_usd_m","realised_gross_anchor_usd_m","uncaptured_gross_usd_m"], barmode="group", title="Dashboard 2 - Country: gross vs net vs anchor-implied realised vs uncaptured (USD m)"))
figs.append(px.bar(origin_tbl, x="origin_class", y="gross_usd_m", color="destination", barmode="group", title="Origin-rule class: theoretical gross savings (USD m)"))
figs.append(px.bar(sector_all, x="sector", y="gross_savings_usd_m", color="sector", title="Dashboard 4 - Sector: theoretical gross tariff savings (USD m)"))
figs.append(px.bar(product.head(25).iloc[::-1], x="net_potential_base_usd", y=product.head(25).iloc[::-1].apply(lambda r: f"{r.destination} {r.hs6} {str(r['product'])[:40]}", axis=1), orientation="h", title="Dashboard 3 - Top 25 HS6 by net potential (base cost, USD)"))
figs.append(px.bar(unc.head(25).iloc[::-1], x="uncaptured_net_base_usd", y=unc.head(25).iloc[::-1].apply(lambda r: f"{r.destination} {r.hs6} {str(r['product'])[:40]}", axis=1), orientation="h", title="Dashboard 5 - Top 25 uncaptured net opportunity (USD, anchor-based)"))
n = national.set_index("metric")
head = f"""<h1>India FTA Net Savings - pilot (UAE CEPA + Australia ECTA, {C.TRADE_YEAR})</h1>
<p><b>Dashboard 1 - National.</b> Covered exports USD {n.loc['exports_usd_m','all_goods']/1e3:,.1f}bn; tariff-valued {n.loc['tariff_coverage_pct','all_goods']:.1f}%; preference-available exports USD {n.loc['pref_available_exports_usd_m','all_goods']/1e3:,.1f}bn (origin UNVERIFIED);
theoretical gross savings USD {n.loc['gross_savings_usd_m','all_goods']:,.0f}m; net (base cost) USD {n.loc['net_base_usd_m','all_goods']:,.0f}m;
anchor-implied realised USD {n.loc['realised_gross_anchor_usd_m','all_goods']:,.0f}m; uncaptured gross USD {n.loc['uncaptured_gross_usd_m','all_goods']:,.0f}m.
Excluding chapters 27 &amp; 71 (free-zone-prone): gross USD {n.loc['gross_savings_usd_m','excl_ch27_ch71_sensitivity']:,.0f}m, uncaptured gross USD {n.loc['uncaptured_gross_usd_m','excl_ch27_ch71_sensitivity']:,.0f}m.</p>
<p style="color:#a00"><b>Read with caveats:</b> theoretical &ne; realised; origin eligibility not verified; compliance cost is a scenario parameter; utilisation is a national anchor/proxy. See data_quality_report.md.</p>"""
html = "<html><head><meta charset='utf-8'><title>FTA Net Savings</title></head><body style='font-family:system-ui;max-width:1100px;margin:auto'>" + head + "".join(fg.to_html(full_html=False, include_plotlyjs=("cdn" if i == 0 else False)) for i, fg in enumerate(figs)) + "<h3>Uncaptured buckets</h3>" + bucket.round(1).to_html(index=False) + "<h3>Data quality</h3>" + dq.to_html(index=False) + "</body></html>"
open(os.path.join(OUT, "dashboard.html"), "w").write(html)
print(country.round(1).T.to_string()); print(national.round(1).to_string()); print(bucket.round(1).to_string()); print(sector_all[["sector","exports_usd_m","gross_savings_usd_m","net_base_usd_m"]].round(0).to_string())
