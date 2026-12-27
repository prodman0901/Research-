"""Parse UAE CEPA Product Specific Rules (Annexure-B of India's Customs Tariff (Determination of Origin of Goods under CEPA India-UAE) Rules 2022).
Output data/clean/uae_psr.csv: key (chapter/4-digit/6-digit) -> rule text + components (WO/CC/CTH/CTSH/SO, VA%, alternative rules)."""
import re, os, sys, subprocess
sys.path.insert(0, os.path.dirname(__file__)); from common import *
import pandas as pd
SRC = "https://cdn.taxguru.in/wp-content/uploads/2022/05/Customs-Tariff-Determination-of-Origin-of-Goods-under-the-Comprehensive-Economic-Partnership-Agreement-between-India-and-the-United-Arab-Emirates-Rules-2022-Annexure.pdf"
pdf = os.path.join(RAW, "roo", "uae_rules_annexure.pdf"); txt = pdf[:-4] + ".txt"
if not os.path.exists(pdf):
    d = cached_get(SRC, os.path.join(RAW, "roo")); open(pdf, "wb").write(d) if d else sys.exit("download failed; put the PDF in data/raw/roo/")
if not os.path.exists(txt): subprocess.run(["pdftotext", "-layout", pdf, txt], check=True)
lines = open(txt, errors="ignore").read().splitlines()
start = next(i for i, l in enumerate(lines) if "TABLE 1" in l); end = next(i for i, l in enumerate(lines) if i > start and "Annexure-C" in l)
ROW = re.compile(r"^(\s*)(\d{1,3})\.\s+((?:Ex\s*)?Chapter\s+\d+|(?:Ex\s*)?\d{4,6}(?:\s*[-,]\s*(?:Ex\s*)?\d{4,6})*)\s{2,}(.*)$")
rows = []; cur = None
for l in lines[start:end]:
    m = ROW.match(l)
    if m:
        parts = re.split(r"\s{2,}", m.group(4).strip()); body_start = l.index(m.group(4))
        desc = parts[0]; rule = parts[-1] if len(parts) > 1 else ""
        rule_col = l.rindex(rule) if rule else None
        cur = dict(no=int(m.group(2)), key=m.group(3), desc=[desc], rule=[rule], rule_col=rule_col); rows.append(cur)
    elif cur is not None and l.strip() and not re.search(r"GAZETTE|PART II|No\.\s+HS Code|Description of Product|^\s*\(PSR\)|\d+\s+\S*भारत|भाग", l):
        ind = len(l) - len(l.lstrip())
        if cur["rule_col"] and ind >= cur["rule_col"] - 3: cur["rule"].append(l.strip())
        else: cur["desc"].append(l.strip())
def expand(key):
    k = key.replace("Ex", "").replace(" ", "")
    ch = re.fullmatch(r"Chapter(\d+)", k)
    if ch: return [("chapter", ch.group(1).zfill(2))]
    out = []
    for piece in k.split(","):
        if "-" in piece:
            a, b = piece.split("-"); out += [("hs4", str(x)) for x in range(int(a), int(b) + 1)]
        else: out.append(("hs4" if len(piece) == 4 else "hs6", piece))
    return out
out = []
for r in rows:
    rule = re.sub(r"\s+", " ", " ".join(x for x in r["rule"] if x)).strip(); k = r["key"]
    va = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)\s*%", rule)]
    for level, code in expand(k):
        out.append(dict(no=r["no"], level=level, code=code, is_ex=k.replace(" ", "").startswith("Ex") or "Ex" in k, description=re.sub(r"\s+", " ", " ".join(r["desc"])),
                        rule_text=rule, wo=rule.startswith("WO"), tariff_shift=("CTSH" if "CTSH" in rule else "CTH" if "CTH" in rule else "CC" if re.search(r"\bCC\b", rule) else ""),
                        va_pct=(max(va) if va else None), special=bool(re.search(r"Certified|Melt|SO\b|process", rule)),
                        source_url=SRC, retrieved_at=now()))
df = pd.DataFrame(out); df.to_csv(os.path.join(CLEAN, "uae_psr.csv"), index=False)
print(len(df), "UAE PSR rows from", df.no.nunique(), "numbered entries;", df.level.value_counts().to_dict(), "| rule missing:", int((df.rule_text == "").sum()))
print(df.rule_text.value_counts().head(8))
