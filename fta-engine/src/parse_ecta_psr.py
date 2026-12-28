"""Parse India-Australia ECTA Annex 4B product-specific rules (Section B of the Indian Rules' Annexure; HS2017, 6-digit).
Source: taxguru copy of the Gazette annexure (Notification 112/2022-Customs NT). Lines NOT listed fall under the ECTA General Rule (CTSH + QVC 35%/45%)."""
import re, os, sys, subprocess
sys.path.insert(0, os.path.dirname(__file__)); from common import *
import pandas as pd
SRC = "https://taxguru.in/wp-content/uploads/2022/12/Section-B-Product-Specific-Rules.pdf"
pdf = os.path.join(RAW, "roo", "ecta_psr.pdf"); txt = pdf[:-4] + ".txt"
if not os.path.exists(pdf):
    d = cached_get(SRC, os.path.join(RAW, "roo")); open(pdf, "wb").write(d) if d else sys.exit("download failed; place PDF at data/raw/roo/ecta_psr.pdf")
if not os.path.exists(txt): subprocess.run(["pdftotext", "-layout", pdf, txt], check=True)
lines = open(txt, errors="ignore").read().splitlines()
ROW = re.compile(r"^\s*(\d{1,4})\.\s+(\d{1,2})\s+(\d{4}\.\d{2})\s+(.*)$")
rows, cur = [], None
for l in lines:
    m = ROW.match(l)
    if m:
        body = m.group(4); parts = re.split(r"\s{2,}", body.strip()); rule = parts[-1] if len(parts) > 1 else ""
        col = l.rindex(rule) if rule else None
        cur = dict(no=int(m.group(1)), hs6=m.group(3).replace(".", ""), desc=[parts[0]], rule=[rule], col=col); rows.append(cur); continue
    if cur is None or not l.strip() or re.search(r"GAZETTE|PART II|भाग|CHAPTER \d+|^\s*\d{1,2}\s+\d{4}\s", l): 
        if cur is not None and re.search(r"CHAPTER \d+|^\s*\d{1,2}\s+\d{4}\s", l): cur = None
        continue
    # split the physical line into column groups (2+ spaces) with positions: groups starting at/after the rule column belong to the rule
    for g in re.finditer(r"\S+(?:\s\S+)*", l):
        if cur["col"] and g.start() >= cur["col"] - 2: cur["rule"].append(g.group(0))
        else: cur["desc"].append(g.group(0))
out = []
for r in rows:
    rule = re.sub(r"\s+", " ", " ".join(x for x in r["rule"] if x)).strip()
    rule = re.sub(r"Agreed PSR proposal|\(\d\)(?!\d)(?![%])", "", rule); rule = re.sub(r"\s+", " ", rule).strip()
    for _ in range(4): rule = re.sub(r"^(.{2,60}?)(?: \1)+$", r"\1", rule)      # header/echo duplicates ("WO WO")
    rule = re.sub(r"QVC\s*\(?(\d+(?:\.\d+)?)%?\)?", r"QVC\1", rule); rule = re.sub(r"QVC\s+(\d+(?:\.\d+)?)%", r"QVC\1", rule); rule = re.sub(r"QVC\s*(?=$|;|or)", "QVC?", rule)
    alts = [a.strip() for a in re.split(r"\s+or\s+|;", rule) if a.strip()]
    def hurdle(a):   # lower = easier; each alternative alone suffices
        qv = re.findall(r"QVC(\d+(?:\.\d+)?)", a); va = float(qv[0]) if qv else None
        if a.startswith("WO"): return (0, "wholly_obtained", None)
        shift = "CTSH" if "CTSH" in a else "CTH" if "CTH" in a else "CC" if re.search(r"\bCC\b", a) else ""
        if "melt" in a.lower(): return (3, "special_process", None)
        if shift and va is None and "QVC" not in a: return (1, "tariff_shift_only", None)
        if shift and va is not None: return (2 + va/100, "tariff_shift_plus_low_VA(<=10%)" if va <= 10 else "tariff_shift_plus_VA(<=40%)" if va <= 40 else "tariff_shift_plus_VA(>40%)", va)
        if va is not None: return (2 + va/100, "VA_only(<=40%)" if va <= 40 else "VA_only(>40%)", va)
        return (9, "unknown", None)
    hs = [hurdle(a) for a in alts] or [(9, "unknown", None)]
    best = min(hs, key=lambda x: x[0])
    out.append(dict(no=r["no"], hs6_hs2017=r["hs6"], description=re.sub(r"\s+", " ", " ".join(r["desc"])), rule_text=rule, easiest_alt_class=best[1], easiest_alt_va=best[2],
                    n_alternatives=len(alts), qvc_value_missing=("QVC?" in rule), source_url=SRC, retrieved_at=now()))
df = pd.DataFrame(out).drop_duplicates("hs6_hs2017"); df.to_csv(os.path.join(CLEAN, "ecta_psr.csv"), index=False)
print(len(df), "ECTA PSR HS6 rows;", df.easiest_alt_class.value_counts().to_dict(), "| QVC value missing:", int(df.qvc_value_missing.sum()))
print(df.rule_text.value_counts().head(10))
