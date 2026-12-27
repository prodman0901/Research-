"""Australia: Customs Tariff Schedule 3 (general/MFN rates) from the official ABF (Home Affairs) site.
Crawls section pages -> chapter pages, parses the tariff tables. Cached; safe to re-run.
Output: data/clean/au_mfn_tariff.csv (hs8 -> rate text, ad-valorem %, is_specific flag)."""
import re, os, sys, csv
from html.parser import HTMLParser
sys.path.insert(0, os.path.dirname(__file__))
from common import *
BASE = "https://www.abf.gov.au"
S3 = BASE + "/importing-exporting-and-manufacturing/tariff-classification/current-tariff/schedule-3"

class T(HTMLParser):
    def __init__(s): super().__init__(); s.rows=[]; s.row=None; s.cell=None
    def handle_starttag(s,t,a):
        if t=="tr": s.row=[]
        elif t in("td","th") and s.row is not None: s.cell=""
        elif t=="br" and s.cell is not None: s.cell+=" "
    def handle_endtag(s,t):
        if t in("td","th") and s.cell is not None: s.row.append(re.sub(r"\s+"," ",s.cell.replace("\u200b","")).strip()); s.cell=None
        elif t=="tr" and s.row is not None:
            if s.row: s.rows.append(s.row)
            s.row=None
    def handle_data(s,d):
        if s.cell is not None: s.cell+=d

def parse_rate(txt):
    t = txt.strip()
    if t.lower() == "free": return 0.0, False
    m = re.fullmatch(r"([\d.]+)%", t)
    if m: return float(m.group(1)), False
    return None, True   # specific / compound / 'See note' -> flagged, never guessed

def main():
    cd = os.path.join(RAW, "abf")
    sec = cached_get(S3, cd)
    if not sec: print("cannot fetch schedule 3"); return
    sections = sorted(set(re.findall(r'href="(/importing[^"]*schedule-3/section-[a-z]+)"', sec.decode("utf8","ignore"))))
    out = []; chapters = []
    for sp in sections:
        h = cached_get(BASE + sp, cd, sleep=0.3)
        if not h: continue
        chapters += sorted(set(re.findall(r'href="(' + re.escape(sp) + r'/chapter-\d+)"', h.decode("utf8","ignore"))))
    print(len(sections), "sections", len(chapters), "chapters")
    for cp in chapters:
        h = cached_get(BASE + cp, cd, sleep=0.3)
        if not h: continue
        p = T(); p.feed(h.decode("utf8","ignore"))
        for r in p.rows:
            if len(r) >= 5 and re.fullmatch(r"\d{4}\.\d{2}\.\d{2}", r[0].replace(" ","")):
                code = r[0].replace(" ","").replace(".","")
                rate, spec = parse_rate(r[4])
                out.append(dict(hs8=code, hs6=code[:6], description=r[3], rate_text=r[4], mfn_adv_pct=rate, needs_manual_review=spec,
                                source_url=BASE+cp, schedule="Customs Tariff Act 1995 Sch.3 (current at retrieval)"))
    import pandas as pd
    df = pd.DataFrame(out).drop_duplicates("hs8")
    df["retrieved_at"] = now()
    df.to_csv(os.path.join(CLEAN, "au_mfn_tariff.csv"), index=False)
    print(len(df), "AU tariff lines;", int(df.needs_manual_review.sum()), "non-ad-valorem flagged")
def sched10a():
    """Schedule 10A (Indian originating goods): official ECTA preferential rates. 'Except for the subheadings in the table, all rates are Free.'"""
    import pandas as pd
    u = S3.replace("schedule-3", "schedule-10a"); h = cached_get(u, os.path.join(RAW, "abf"))
    if not h: return
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", h.decode("utf8", "ignore"), flags=re.S)
    note = re.search(r"Except for the subheadings[^<]{0,80}", t); p = T(); p.feed(t); rows = []
    for r in p.rows:
        if len(r) >= 4 and re.fullmatch(r"\d{4}\.\d{2}\.\d{2}", r[1].replace(" ", "")): rows.append(dict(hs8=r[1].replace(".", "").replace(" ", ""), ecta_rate_text=r[3], source_url=u, retrieved_at=now(), schedule_note=note.group(0) if note else ""))
    pd.DataFrame(rows).to_csv(os.path.join(CLEAN, "au_ecta_exceptions.csv"), index=False); print(len(rows), "ECTA non-free lines (Schedule 10A)")
main(); sched10a()
