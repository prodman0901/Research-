"""Worldwide ANNUAL trade by HS6 (all reporting countries, partner = World), free Comtrade tier.
Recent months vs same months a year earlier, imports and exports.
  COMTRADE_KEY=... python fetch_world_annual.py --year 2024   # compares 2019 and 2024
Resumable (.cache_world_annual/), one request at a time, stops cleanly on quota.
Writes world_annual_long.csv (reporter, flow, hs6, period, value_usd).
"""
import argparse, glob, os, sys, time
import pandas as pd, requests

API = "https://comtradeapi.un.org/data/v1/get/C/A/HS"
REF = "https://comtradeapi.un.org/files/v1/app/reference/HS.json"
KEY = os.environ.get("COMTRADE_KEY") or sys.exit("Set COMTRADE_KEY")
H = {"Ocp-Apim-Subscription-Key": KEY}
BASE = dict(partnerCode=0, partner2Code=0, customsCode="C00", motCode=0, flowCode="M,X")


def call(params):
    for k in range(6):
        try:
            r = requests.get(API, params={**BASE, **params}, headers=H, timeout=240)
            if r.status_code == 200:
                time.sleep(1.1)
                return r.json().get("data", [])
            if r.status_code == 403 and "quota" in r.text.lower():
                sys.exit("Quota used up: " + r.text[:100])
        except requests.RequestException:
            pass
        time.sleep(4 * (k + 1))
    sys.exit("request kept failing; re-run to resume")


a = argparse.ArgumentParser()
a.add_argument("--year", type=int, default=2024)
a.add_argument("--batch", type=int, default=60)
a.add_argument("--out", default="world_annual_long.csv")
a = a.parse_args()
per = [str(a.year - 5), str(a.year)]  # e.g. 2019 and 2024
ref = requests.get(REF, timeout=60).json()["results"]
codes = [str(x["id"]) for x in ref if len(str(x["id"])) == 6 and str(x["id"]).isdigit()]
os.makedirs(".cache_world_annual", exist_ok=True)
n = (len(codes) + a.batch - 1) // a.batch
for i in range(n):
    f = f".cache_world_annual/{i}.pkl"
    if os.path.exists(f):
        continue
    cs = codes[i * a.batch:(i + 1) * a.batch]
    rows = call({"period": ",".join(per), "cmdCode": ",".join(cs)})
    if len(rows) >= 99000:
        sys.exit(f"batch {i} hit the row cap; lower --batch")
    d = pd.DataFrame(rows)
    if len(d):
        d = d[["reporterCode", "flowCode", "cmdCode", "period", "primaryValue"]]
    d.to_pickle(f)
    print(f"{i+1}/{n} rows={len(rows)}", flush=True)
parts = [pd.read_pickle(f) for f in glob.glob(".cache_world_annual/*.pkl")]
df = pd.concat([p for p in parts if len(p)], ignore_index=True)
df.columns = ["reporter", "flow", "hs6", "period", "value_usd"]
df.to_csv(a.out, index=False)
print("wrote", len(df), "rows to", a.out)
