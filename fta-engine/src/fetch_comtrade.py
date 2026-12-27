"""India exports to partner markets at HS6 from UN Comtrade (reporter=India) + partner-reported mirror imports.
Needs COMTRADE_KEY env var (free key from comtradeapi.un.org). Cached; resumable."""
import os, sys, json, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
from common import *
import pandas as pd
KEY = os.environ.get("COMTRADE_KEY", "")
API = "https://comtradeapi.un.org/data/v1/get/C/A/HS"
PARTNERS = {"UAE": 784, "AUS": 36}
def pull(reporter, partner, year, flow):
    q = dict(reporterCode=reporter, partnerCode=partner, period=year, flowCode=flow, partner2Code=0, customsCode="C00", motCode=0, cmdCode="AG6", includeDesc="true")
    url = API + "?" + urllib.parse.urlencode(q)
    d = cached_get(url, os.path.join(RAW, "comtrade"), headers={"Ocp-Apim-Subscription-Key": KEY}, sleep=1.2)
    if not d: return []
    j = json.loads(d); return j.get("data", [])
def main(years):
    rows = []
    for y in years:
        for name, pc in PARTNERS.items():
            for rep, flow, tag in ((699, "X", "india_export"), (pc, "M", "mirror_import")):
                for r in pull(rep, 699 if tag == "mirror_import" else pc, y, flow):
                    rows.append(dict(trade_year=y, partner=name, series=tag, hs6=r["cmdCode"], product=r.get("cmdDesc"),
                                     value_usd=r.get("primaryValue"), cif_usd=r.get("cifvalue"), fob_usd=r.get("fobvalue"),
                                     qty=r.get("qty"), qty_unit=r.get("qtyUnitAbbr"), net_wgt_kg=r.get("netWgt"),
                                     valuation_basis=("FOB" if tag=="india_export" else "CIF"), source="UN Comtrade", source_url=API))
    df = pd.DataFrame(rows); df["retrieved_at"] = now()
    fp = os.path.join(CLEAN, "trade_flows_hs6.csv")
    if os.path.exists(fp):   # merge with earlier pulls; the newly pulled years replace same-year rows
        old = pd.read_csv(fp, dtype={"hs6": str}); df = pd.concat([old[~old.trade_year.isin(years)], df], ignore_index=True)
    df.to_csv(fp, index=False); print(df.groupby(["trade_year","partner","series"]).agg(n=("hs6","count"), usd_bn=("value_usd", lambda s: s.sum()/1e9)))
if __name__ == "__main__": main([int(a) for a in sys.argv[1:]] or [2024, 2025])
