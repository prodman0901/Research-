"""Core calculation engine. Every output row carries its inputs + formula text + source URLs. Deterministic; no network."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from common import *
import config as C
import pandas as pd, numpy as np

def sector(h6):
    for n, p in C.SECTORS:
        if p(h6): return n
    return "Other"

def uae_rates(df, year):
    """Calendar-year UAE preferential rate from the Annex 2B year columns. CEPA year n starts 1 May (2022+n-1):
    Jan-Apr of `year` -> CEPA year (year-2022), May-Dec -> CEPA year (year-2022+1). Months weight the two (no seasonality data -> flat)."""
    y_a = year - 2022; y_b = y_a + 1
    wa, wb = 4/12, 8/12
    ra, rb = df[f"year{y_a}"], df[f"year{y_b}"]
    df = df.copy(); df["pref_rate_pct"] = ra * wa + rb * wb
    df["pref_basis"] = f"Annex 2B Year{y_a} (Jan-Apr {year}, 4/12) + Year{y_b} (May-Dec, 8/12)"
    return df

def build_tariffs(year):
    t = []
    u = pd.read_csv(os.path.join(CLEAN, "uae_cepa_schedule.csv"), dtype={"hs8": str, "hs6": str})
    u = uae_rates(u, year)
    # 'Special goods' / Excluded / Prohibited: no preference is available -> pref = base (zero saving), flagged.
    nopref = u.offer_code.isin(["F", "G", "H"])
    u["mfn_rate_pct"] = u.uae_base_rate_pct
    u.loc[nopref, "pref_rate_pct"] = u.loc[nopref, "mfn_rate_pct"]
    u["tariff_flag"] = np.where(u.offer_code.isin(["G"]), "prohibited", np.where(u.offer_code.isin(["F", "H"]), "excluded_or_special_no_preference",
                         np.where(u.mfn_rate_pct.isna() | u.pref_rate_pct.isna(), "missing_rate", "ok")))
    u["destination"] = "UAE"; u["agreement"] = "India-UAE CEPA"
    u["mfn_source"] = "Annex 2B 'UAE Tariff (%)' = base rate at Dec 2021 (GCC CET); not re-verified against current UAE tariff"
    t.append(u[["destination","agreement","hs8","hs6","description","mfn_rate_pct","pref_rate_pct","offer_code","tariff_flag","pref_basis","mfn_source","source_url","retrieved_at"]])
    a = pd.read_csv(os.path.join(CLEAN, "au_mfn_tariff.csv"), dtype={"hs8": str, "hs6": str})
    # General rate = leading token of rate_text; compound/specific duties are flagged, never guessed.
    lead = a.rate_text.str.extract(r"^\s*(Free|[\d.]+%)\s*(.*)$")
    a["mfn_rate_pct"] = lead[0].map(lambda x: 0.0 if x == "Free" else (float(x[:-1]) if isinstance(x, str) else np.nan))
    compound = a.rate_text.str.contains(r"\$|/kg|/L|per ", regex=True, na=False)
    a.loc[compound, "mfn_rate_pct"] = np.nan
    e10 = pd.read_csv(os.path.join(CLEAN, "au_ecta_exceptions.csv"), dtype=str)
    e10["adv"] = e10.ecta_rate_text.str.extract(r"^\s*([\d.]+)%\s*$")[0].astype(float)      # purely ad-valorem exception rates are valued; specific duties stay flagged
    adv = dict(zip(e10.hs8, e10.adv)); in10a = a.hs8.isin(set(e10.hs8)) & ~a.hs8.map(lambda h: adv.get(h, np.nan) == adv.get(h, np.nan))
    a["pref_rate_pct"] = np.where(a.mfn_rate_pct.notna() & ~a.hs8.isin(set(e10.hs8)), 0.0, a.hs8.map(adv))   # Schedule 10A: Free except listed lines
    in10a = a.hs8.isin(set(e10.hs8)) & a.pref_rate_pct.isna()
    a.loc[in10a, "mfn_rate_pct"] = np.nan
    a["offer_code"] = np.where(in10a, "ECTA-10A-specific", "ECTA-Free"); a["tariff_flag"] = np.where(in10a, "ecta_specific_duty_needs_manual", np.where(compound, "specific_or_compound_duty_needs_manual", "ok"))
    a["destination"] = "AUS"; a["agreement"] = "India-Australia ECTA"
    a["pref_basis"] = "ABF Customs Tariff Schedule 10A (Indian originating goods): all rates Free except listed alcohol subheadings"
    a["mfn_source"] = "ABF Customs Tariff Schedule 3 general rate (current at retrieval; India may also qualify for 'DC' developing-country rates on some lines - not applied)"
    a["source_url"] = a.source_url
    t.append(a[["destination","agreement","hs8","hs6","description","mfn_rate_pct","pref_rate_pct","offer_code","tariff_flag","pref_basis","mfn_source","source_url","retrieved_at"]])
    return pd.concat(t, ignore_index=True)

def hs6_tariffs(tl):
    g = tl.groupby(["destination", "hs6"])
    o = g.agg(agreement=("agreement","first"), n_lines=("hs8","count"), mfn_rate_pct=("mfn_rate_pct","mean"), mfn_min=("mfn_rate_pct","min"), mfn_max=("mfn_rate_pct","max"),
              pref_rate_pct=("pref_rate_pct","mean"), pref_max=("pref_rate_pct","max"), offer_codes=("offer_code", lambda s: ",".join(sorted(set(s)))),
              flags=("tariff_flag", lambda s: ",".join(sorted(set(s)))), pref_basis=("pref_basis","first"), mfn_source=("mfn_source","first"),
              source_url=("source_url","first"), description=("description","first")).reset_index()
    o["lines_mixed_rates"] = (o.mfn_max - o.mfn_min > 0.001)
    return o

def run(year=None):
    year = year or C.TRADE_YEAR
    tr = pd.read_csv(os.path.join(CLEAN, "trade_flows_hs6.csv"), dtype={"hs6": str})
    ex = tr[(tr.series == "india_export") & (tr.trade_year == year) & (tr.hs6.str.len() == 6) & (~tr.hs6.isin(["TOTAL","000000"]))].copy()
    ex = ex.rename(columns={"partner": "destination"})
    tl = build_tariffs(year); tl.to_csv(os.path.join(CLEAN, "tariff_lines_all.csv"), index=False)
    t6 = hs6_tariffs(tl); t6.to_csv(os.path.join(CLEAN, "tariff_hs6.csv"), index=False)
    # HS-version bridge: user-editable data/manual/hs_concordance.csv maps trade HS6 -> schedule HS6 where editions differ.
    cc = os.path.join(MANUAL, "hs_concordance.csv")
    ex["hs6_schedule"] = ex.hs6
    if os.path.exists(cc):
        c = pd.read_csv(cc, dtype=str).rename(columns={"hs6_trade": "hs6", "hs6_schedule": "hs6_sched"})
        ex = ex.merge(c[["destination", "hs6", "hs6_sched"]], on=["destination", "hs6"], how="left")
        known = set(zip(t6.destination, t6.hs6))
        use = ex.hs6_sched.notna() & ~pd.Series(list(zip(ex.destination, ex.hs6)), index=ex.index).isin(known)
        ex.loc[use, "hs6_schedule"] = ex.loc[use, "hs6_sched"]
    t6j = t6.rename(columns={"hs6": "hs6_schedule"})
    m = ex.merge(t6j, on=["destination", "hs6_schedule"], how="left", suffixes=("", "_t"))
    m["concordance_applied"] = m.hs6 != m.hs6_schedule
    m["tariff_matched"] = m.mfn_rate_pct.notna() & m.pref_rate_pct.notna()
    m["cif_uplift"] = m.destination.map(C.CIF_UPLIFT)
    m["duty_base_usd"] = m.value_usd * (1 + m.cif_uplift)
    m["sector"] = m.hs6.map(sector)
    m["baseline_duty_usd"] = m.duty_base_usd * m.mfn_rate_pct / 100                 # A
    m["preferential_duty_usd"] = m.duty_base_usd * m.pref_rate_pct / 100            # B
    m["gross_tariff_opportunity_usd"] = m.baseline_duty_usd - m.preferential_duty_usd   # C (theoretical, if 100% of the line qualifies)
    import origin
    oc = origin.build(m); m = m.merge(oc[["destination", "hs6", "rule_text", "rule_level", "va_min", "va_max", "origin_class", "origin_source"]].rename(columns={"rule_text": "origin_rule_text"}), on=["destination", "hs6"], how="left")
    m["origin_eligibility"] = "RULE_KNOWN_FIRM_COMPLIANCE_UNVERIFIED"   # D: rule text mapped; whether a given exporter meets it is not observable
    m.loc[m.origin_class.isin(["unknown", "ecta_general_rule_or_unretrieved_PSR"]), "origin_eligibility"] = "RULE_NOT_FULLY_KNOWN"
    # product-level utilisation overrides (optional manual file) take precedence over national anchors
    mu = os.path.join(MANUAL, "utilisation_by_hs.csv")
    for k, pct in C.COMPLIANCE_COST_PCT_SCENARIOS.items():                          # E/F: cost only where there is a saving to claim
        cost = np.where(m.gross_tariff_opportunity_usd > 0, m.value_usd * pct / 100, 0.0)
        m[f"compliance_cost_{k}_usd"] = cost
        m[f"net_potential_{k}_usd"] = m.gross_tariff_opportunity_usd - cost
    m["claim_worthwhile_base"] = m.net_potential_base_usd > 0
    m["formula"] = "gross = value_usd*(1+cif_uplift)*(MFN%-PREF%)/100 ; net = gross - value_usd*cost% (only if gross>0)"
    m["trade_source"] = "UN Comtrade, reporter India(699), HS6, annual, FOB"
    m["trade_source_url"] = "https://comtradeapi.un.org/data/v1/get/C/A/HS"
    # H: realised/uncaptured use official anchors only (never invented)
    ua = pd.read_csv(os.path.join(CLEAN, "utilisation_anchors.csv"))
    m["realised_rate_anchor"] = m.destination.map(dict(zip(ua.destination, ua.rate)))
    m["realised_anchor_type"] = m.destination.map(dict(zip(ua.destination, ua.anchor_type)))
    m["realised_anchor_source"] = "national anchor"
    if os.path.exists(mu):
        o = pd.read_csv(mu, dtype={"hs6": str}); o = o.dropna(subset=["rate"])
        if len(o):
            m = m.merge(o[["destination", "hs6", "rate", "source"]].rename(columns={"rate": "_r", "source": "_s"}), on=["destination", "hs6"], how="left")
            hit = m._r.notna(); m.loc[hit, "realised_rate_anchor"] = m.loc[hit, "_r"]; m.loc[hit, "realised_anchor_type"] = "product_level_manual"; m.loc[hit, "realised_anchor_source"] = m.loc[hit, "_s"]; m = m.drop(columns=["_r", "_s"])
    m["realised_gross_usd"] = m.gross_tariff_opportunity_usd * m.realised_rate_anchor           # share of eligible trade assumed to follow national average (flagged)
    m["uncaptured_gross_usd"] = m.gross_tariff_opportunity_usd * (1 - m.realised_rate_anchor)
    m["uncaptured_net_base_usd"] = np.where(m.gross_tariff_opportunity_usd > 0, m.uncaptured_gross_usd - m.value_usd * (1 - m.realised_rate_anchor) * C.COMPLIANCE_COST_PCT_SCENARIOS[C.BASE_SCENARIO] / 100, 0)
    m.to_csv(os.path.join(CLEAN, "product_level_savings.csv"), index=False)
    return m, tl, t6

if __name__ == "__main__":
    m, tl, t6 = run()
    g = m.groupby("destination").agg(export_usd_bn=("value_usd", lambda s: s.sum()/1e9),
        matched_pct=("tariff_matched", lambda s: 100*s.mean()),
        gross_usd_m=("gross_tariff_opportunity_usd", lambda s: s.sum()/1e6), net_base_usd_m=("net_potential_base_usd", lambda s: s.sum()/1e6))
    print(g.round(2))
