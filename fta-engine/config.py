"""All assumptions live here. Change a value, re-run `bash run_all.sh`, outputs regenerate. Nothing is hidden in code."""
TRADE_YEAR = 2025                      # latest complete calendar year in UN Comtrade for India (reporter 699)
AGREEMENTS = {
  "UAE": dict(name="India-UAE CEPA", partner_code=784, in_force="2022-05-01", status="OPERATIONAL",
              status_source="PWC/Deloitte/PIB notes; MoET agreement page", year_index_rule="Year n runs 1 May of 2022+n-1 to 30 Apr"),
  "AUS": dict(name="India-Australia ECTA", partner_code=36, in_force="2022-12-29", status="OPERATIONAL",
              status_source="DFAT: entered into force 29 Dec 2022"),
}
NOT_IN_PILOT = {
  "EU":  "India-EU FTA signed 16 Dec 2026; NOT in force (expected 2027). Excluded: no preferential tariff applies in trade year 2025.",
  "UK":  "India-UK CETA in force from 15 Jul 2026. Not applicable to trade year 2025; add when a complete post-July-2026 year exists.",
}
# Customs value: UAE levies duty on CIF; Comtrade exports are FOB. Uplift for freight+insurance. 0 = conservative (understates UAE savings).
CIF_UPLIFT = {"UAE": 0.0, "AUS": 0.0}   # Australia uses FOB-based customs value
# Compliance cost scenarios -- ILLUSTRATIVE PARAMETERS, NOT SOURCED DATA. Cost of obtaining/using preference, as % of preferential trade value.
COMPLIANCE_COST_PCT_SCENARIOS = {"low": 0.10, "base": 0.25, "high": 0.50}
BASE_SCENARIO = "base"
# Officially stated utilisation anchors (value share of exports using preference). Only add figures with a source.
UTILISATION_ANCHORS = {
  "AUS": dict(rate=0.25, basis="Midpoint of RBI Governor's reported 20-30% of eligible exports using FTA benefits (Nov 2026, press report). A 84% ECTA figure (Dept of Commerce via press, Aug 2025) conflicts and is NOT used.",
              source="Press report of RBI Governor remarks (secondary); conflicting 84% figure: Business Standard/Tribune", verified_primary=False),
  "UAE": dict(rate=None, basis="Only COO counts and cumulative COO-backed exports published (240,000 COOs / USD 19.87bn by Feb 2025; 4.45 lakh COOs by Jul 2026)",
              source="PIB / Lok Sabha replies via press summaries (secondary)", verified_primary=False),
}
UAE_COO_BACKED_EXPORTS_USD = 19.87e9      # cumulative since 1 May 2022 to ~Feb 2025 (PIB, secondary). Used only for a proxy rate.
SECTORS = [  # first match wins; (name, predicate on hs6)
  ("Automotive components", lambda h: h[:4] in ("8708","8714","8407","8409","8483","8511","4011")),
  ("Gems & jewellery",      lambda h: h[:2]=="71"),
  ("Pharmaceuticals",       lambda h: h[:2] in ("30",) or h[:4]=="2936"),
  ("Electronics",           lambda h: h[:2]=="85" or h[:4]=="9013"),
  ("Leather & footwear",    lambda h: h[:2] in ("41","42","43","64")),
  ("Textiles & apparel",    lambda h: "50"<=h[:2]<="63"),
  ("Chemicals",             lambda h: h[:2] in ("28","29","31","32","33","34","35","36","37","38","39","40")),
  ("Engineering goods",     lambda h: h[:2] in ("72","73","74","75","76","78","79","80","81","82","83","84","86","87","88","89","90","91","92","94","95","96")),
  ("Agriculture & food",    lambda h: "01"<=h[:2]<="24"),
  ("Mineral fuels",         lambda h: h[:2] in ("25","26","27")),
]
