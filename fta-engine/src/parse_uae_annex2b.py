"""Parse India-UAE CEPA Annex 2B (UAE tariff commitments) from the official PDF text -> data/clean/uae_cepa_schedule.csv
Source: commerce.gov.in Annex 2B PDF (see SRC). Requires `pdftotext` (poppler) or a pre-extracted .txt in data/raw/cepa."""
import re, os, sys, subprocess
sys.path.insert(0, os.path.dirname(__file__))
from common import *
import pandas as pd
SRC = "https://www.commerce.gov.in/files/2025-04/Chapter-2-Annex-2B-Final-UAE-Revised-Market-Access-Offer-2118-Dec-18-2021.pdf"
pdf = os.path.join(RAW, "cepa", "uae_annex2b.pdf"); txt = pdf[:-4] + ".txt"
if not os.path.exists(pdf):
    d = cached_get(SRC, os.path.join(RAW, "cepa")); 
    if d: open(pdf, "wb").write(d)
if not os.path.exists(txt): subprocess.run(["pdftotext", "-layout", pdf, txt], check=True)
LINE = re.compile(r"^\s*(?:\d+\s+)?(\d{7,8})\s+(.*?)\s{2,}(\d+(?:\.\d+)?|Prohibited|Special goods|Excluded)\s+(A|C|D|E|TR|F|G|H)\s{2,}(.*)$")
rows = []
for ln in open(txt, errors="ignore"):
    m = LINE.match(ln.rstrip("\n"))
    if not m: continue
    code, desc, mfn, offer, tail = m.groups()
    yrs = [x.strip() for x in re.split(r"\s{2,}", tail.strip()) if x.strip()]
    def f(x):
        try: return float(x)
        except: return None
    r = dict(hs8=code.zfill(8), description=desc.strip(" -"), uae_base_rate_pct=f(mfn), base_rate_text=mfn, offer_code=offer)
    for i in range(10): r[f"year{i+1}"] = f(yrs[i]) if i < len(yrs) else None
    r["year_text_flag"] = any(f(y) is None for y in yrs[:10]) if yrs else True
    rows.append(r)
df = pd.DataFrame(rows).drop_duplicates("hs8")
df["hs6"] = df.hs8.str[:6]; df["source_url"] = SRC; df["retrieved_at"] = now()
df["agreement"] = "India-UAE CEPA"; df["in_force_from"] = "2022-05-01"
df.to_csv(os.path.join(CLEAN, "uae_cepa_schedule.csv"), index=False)
print(len(df), "UAE schedule lines parsed"); print(df.offer_code.value_counts().to_dict())
