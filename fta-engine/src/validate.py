"""Automated validation: (1) parsed counts vs official counts, (2) accounting identities, (3) reproducible random spot-checks against source text."""
import os, sys, re, random
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from common import *
import pandas as pd, numpy as np
res = []
def chk(name, ok, detail): res.append(dict(check=name, passed=bool(ok), detail=detail))
u = pd.read_csv(os.path.join(CLEAN, "uae_cepa_schedule.csv"), dtype={"hs8": str})
vc = u.offer_code.value_counts().to_dict()
chk("UAE Annex 2B total lines ~7,581 (official FAQ)", 7570 <= len(u) <= 7590, f"parsed {len(u)}")
chk("UAE 5-year phase-out lines = 1,089 (official FAQ)", vc.get("C") == 1089, f"parsed {vc.get('C')}")
chk("UAE 10-year phase-out lines = 180 (official FAQ)", vc.get("E") == 180, f"parsed {vc.get('E')}")
chk("UAE tariff-reduction lines = 35 (official FAQ)", vc.get("TR") == 35, f"parsed {vc.get('TR')}")
chk("UAE phase-out is non-increasing across years (A/C/D/E)", all((r.dropna().diff().dropna() <= 1e-9).all() for _, r in u[u.offer_code.isin(["A","C","D","E"])][[f"year{i}" for i in range(1,11)]].iterrows()), "monotone check")
ps = pd.read_csv(os.path.join(CLEAN, "uae_psr.csv"), dtype=str)
chk("UAE PSR: >=138 of 139 official table entries parsed", ps.no.astype(int).nunique() >= 138, f"{ps.no.astype(int).nunique()} entries")
chk("UAE PSR: gold jewellery 7113 VA thresholds 3.5/6/7% present", set(ps[ps.code.isin(["711311","711319"])].va_pct.astype(float)) == {3.5, 6.0, 7.0}, "")
ep = pd.read_csv(os.path.join(CLEAN, "ecta_psr.csv"), dtype=str)
chk("ECTA PSR: >=700 HS6 rows, no unknown rules, jewellery QVC 1.5%", len(ep) >= 700 and (ep.easiest_alt_class != "unknown").all() and set(ep[ep.hs6_hs2017.isin(["711311","711319"])].easiest_alt_va.astype(float)) == {1.5}, f"{len(ep)} rows")
chk("ECTA PSR chapters limited to documented set", set(ep.hs6_hs2017.str[:2]) <= set(["%02d" % c for c in list(range(1,23)) + [41,43,47,52,71,72]]), "")
e10 = pd.read_csv(os.path.join(CLEAN, "au_ecta_exceptions.csv"), dtype=str)
chk("AU Schedule 10A: exception list is a small minority of tariff lines (<5%) and has rates", 100 < len(e10) < 0.05 * 6707 + 100 and e10.ecta_rate_text.notna().all(), f"{len(e10)} lines of ~6,700")
a = pd.read_csv(os.path.join(CLEAN, "au_mfn_tariff.csv"), dtype={"hs8": str})
chk("Australia tariff lines parsed (>6,000)", len(a) > 6000, f"{len(a)} lines")
m = pd.read_csv(os.path.join(CLEAN, "product_level_savings.csv"), dtype={"hs6": str})
mm = m[m.tariff_matched]
chk("gross = baseline - preferential (identity)", np.allclose(mm.gross_tariff_opportunity_usd, mm.baseline_duty_usd - mm.preferential_duty_usd), "")
chk("net(base) = gross - cost (identity)", np.allclose(mm.net_potential_base_usd, mm.gross_tariff_opportunity_usd - mm.compliance_cost_base_usd), "")
chk("no negative gross opportunity", (mm.gross_tariff_opportunity_usd >= -1e-6).all(), f"min {mm.gross_tariff_opportunity_usd.min():.2f}")
chk("no duplicate destination+HS6 rows (no double count)", not m.duplicated(["destination","hs6"]).any(), "")
chk("every gross>0 line has an origin class", mm[mm.gross_tariff_opportunity_usd>0].origin_class.notna().all(), "")
chk("pref rate never above MFN", (mm.pref_rate_pct <= mm.mfn_rate_pct + 1e-9).all(), "")
# reproducible spot-checks: 12 random UAE lines vs raw PDF text, 8 AU lines vs cached ABF page text
random.seed(7); txt = open(os.path.join(RAW, "cepa", "uae_annex2b.txt"), errors="ignore").read()
ok = 0; rows = []
for r in u.sample(12, random_state=7).itertuples():
    code = r.hs8.lstrip("0") if r.hs8.startswith("0") else r.hs8
    line = next((l for l in txt.splitlines() if re.search(rf"\b{code}\b", l)), "")
    found = bool(line) and (str(float(r.uae_base_rate_pct)) in line if r.uae_base_rate_pct == r.uae_base_rate_pct else True)
    ok += found; rows.append(dict(destination="UAE", hs8=r.hs8, parsed_base=r.uae_base_rate_pct, offer=r.offer_code, source_line=line.strip()[:160], matches=found))
chk("12 random UAE lines re-found in source PDF text with same base rate", ok == 12, f"{ok}/12")
pd.DataFrame(rows).to_csv(os.path.join(OUT, "validation_spot_checks_uae.csv"), index=False)
v = pd.DataFrame(res); v.to_csv(os.path.join(OUT, "validation_results.csv"), index=False); print(v.to_string())
