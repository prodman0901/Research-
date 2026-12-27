"""Rules-of-origin classification per HS6 (rule text only; NOT a determination that any shipment qualifies).
UAE CEPA: official Product Specific Rules (Annexure-B). Precedence: hs6 entry > heading entry > chapter entry; 'Ex' entries listed separately win over chapter default.
ECTA: Annex 4B table not retrievable here (DFAT blocked) -> only the official GENERAL RULE (ABF guide) is recorded; per-line PSR = 'unknown'."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__)); from common import *
import pandas as pd, numpy as np
def classify(rule, va):
    if not isinstance(rule, str) or not rule: return "unknown"
    if rule.startswith("WO"): return "wholly_obtained"
    if any(k in rule for k in ("Certified", "Melt")): return "special_process"
    if va is not None and va == va:
        if va <= 10: return "tariff_shift_plus_low_VA(<=10%)"
        if va <= 40: return "tariff_shift_plus_VA(<=40%)"
        return "tariff_shift_plus_VA(>40%)"
    return "tariff_shift_only"
def uae_origin(hs6_list):
    p = pd.read_csv(os.path.join(CLEAN, "uae_psr.csv"), dtype={"code": str})
    out = []
    for h in hs6_list:
        for lvl, key in (("hs6", h), ("hs4", h[:4]), ("chapter", h[:2])):
            r = p[(p.level == lvl) & (p.code == key)]
            if len(r): break
        if not len(r): out.append(dict(hs6=h, rule_text=None, rule_level=None, va_min=np.nan, va_max=np.nan, origin_class="unknown")); continue
        va = r.va_pct.dropna()
        cls = classify(r.rule_text.iloc[0], va.max() if len(va) else None)
        out.append(dict(hs6=h, rule_text=" | ".join(sorted(set(r.rule_text))), rule_level=lvl, va_min=va.min() if len(va) else np.nan, va_max=va.max() if len(va) else np.nan, origin_class=cls,
                        origin_source="India CEPA-UAE Rules 2022 Annexure-B (Product Specific Rules)"))
    return pd.DataFrame(out)
def build(m):
    u = uae_origin(sorted(m[m.destination == "UAE"].hs6.unique())); u["destination"] = "UAE"
    a = pd.DataFrame({"hs6": sorted(m[m.destination == "AUS"].hs6.unique())}); a["destination"] = "AUS"
    a["rule_text"] = "General Rule: CTSH + QVC>=35% (build-up) or >=45% (build-down), unless listed in Annex 4B (table NOT retrieved)"
    a["rule_level"] = "general_rule_only"; a["origin_class"] = "ecta_general_rule_or_unretrieved_PSR"; a["va_min"] = 35.0; a["va_max"] = 45.0
    a["origin_source"] = "ABF 'ECTA Rules of Origin' guide, 17 Mar 2023 (https://www.abf.gov.au/free-trade-agreements/files/ECTA-rules-of-origin.pdf)"
    return pd.concat([u, a], ignore_index=True)
