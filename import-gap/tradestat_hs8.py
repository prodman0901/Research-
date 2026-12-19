"""India imports/exports at 8-digit HS level from TradeStat (tradestat.commerce.gov.in).
One form post per (flow, report, year) returns every 8-digit product for that
year and the year before, with value, share and growth.

  python tradestat_hs8.py --year 2025      # 2025 = FY 2025-26
Writes tradestat/hs8_<flow>_<report>_fy<year>.csv and tradestat/hs8_fy<year>_merged.csv
"""
import argparse, os, re, sys, time
from io import StringIO
import pandas as pd, requests

BASE = "https://tradestat.commerce.gov.in/eidb/"
HDR = {"User-Agent": "Mozilla/5.0"}
F = {  # flow -> (page, year field, level field, hscode field, report field)
    "import": ("commodity_wise_import", "Eidb_YearCwi", "Eidb_ComLevelCwi", "Eidb_hscodeCwi", "Eidb_ReportCwi"),
    "export": ("commodity_wise_export", "EidbYearCwe", "EidbComLevelCwe", "Eidb_hscodeCwe", "Eidb_ReportCwe"),
}
REPORT = {"inr_cr": "1", "usd_m": "2", "qty": "3"}


def pull(flow, rep, year):
    page, fy, fl, fh, fr = F[flow]
    url = BASE + page
    s = requests.Session(); s.headers.update(HDR)
    tok = re.search(r'name="_token" value="([^"]+)"', s.get(url, timeout=60).text).group(1)
    data = {"_token": tok, fy: str(year), "commodityType": "all", fl: "8", fh: "", fr: REPORT[rep]}
    for k in range(4):
        r = s.post(url, data=data, headers={"Referer": url}, timeout=300)
        if r.status_code == 200 and "<table" in r.text:
            t = pd.read_html(StringIO(r.text), dtype_backend="numpy_nullable")[-1]
            return t
        time.sleep(5 * (k + 1))
    sys.exit(f"failed: {flow} {rep} {year} (HTTP {r.status_code})")


def main():
    a = argparse.ArgumentParser(); a.add_argument("--year", type=int, default=2025)
    a = a.parse_args()
    os.makedirs("tradestat", exist_ok=True)
    parts = []
    for flow in F:
        for rep in REPORT:
            f = f"tradestat/hs8_{flow}_{rep}_fy{a.year}.csv"
            if os.path.exists(f):
                t = pd.read_csv(f, dtype={"hs8": str})
            else:
                t = pull(flow, rep, a.year)
                cols = list(t.columns)  # S.No., HSCode, Commodity, prevFY, share, curFY, share, growth
                t = pd.DataFrame({"hs8": t[cols[1]].astype(str).str.zfill(8), "commodity": t[cols[2]],
                                  "prev": pd.to_numeric(t[cols[3]], errors="coerce"),
                                  "cur": pd.to_numeric(t[cols[5]], errors="coerce")})
                t.to_csv(f, index=False)
                print("saved", f, len(t), flush=True)
                time.sleep(2)
            t = t.rename(columns={"prev": f"{flow}_{rep}_prev", "cur": f"{flow}_{rep}_cur"}).set_index("hs8")
            parts.append(t.drop(columns="commodity") if parts else t)
    m = pd.concat(parts, axis=1)
    m.reset_index().to_csv(f"tradestat/hs8_fy{a.year}_merged.csv", index=False)
    print("merged", m.shape)


if __name__ == "__main__":
    main()
