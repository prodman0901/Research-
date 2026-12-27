"""Utilisation anchors. Only official/secondary-reported figures; never shipment-level, never invented.
UAE: derived PROXY = cumulative COO-backed exports (PIB, secondary) / India's total exports to UAE over the same window (Comtrade)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from common import *
import config as C
import pandas as pd
tr = pd.read_csv(os.path.join(CLEAN, "trade_flows_hs6.csv"), dtype={"hs6": str})
tot = tr[(tr.series=="india_export")&(tr.partner=="UAE")].groupby("trade_year").value_usd.sum()
# window: 1 May 2022 .. ~end Feb 2025 (PIB statement date Feb 2025). Calendar-month weights, flat within year (assumption).
den = tot[2022]*8/12 + tot[2023] + tot[2024] + tot[2025]*2/12
rows = [dict(destination="UAE", rate=C.UAE_COO_BACKED_EXPORTS_USD/den, anchor_type="derived_proxy",
             basis=f"USD {C.UAE_COO_BACKED_EXPORTS_USD/1e9:.2f}bn COO-backed exports / USD {den/1e9:.1f}bn total India exports to UAE (May-2022..Feb-2025, approx. month weights)",
             source="PIB press release 18 Feb 2025 PRID 2104450 (COO count and value; fetched & read) + UN Comtrade denominator", verified_primary=True)]
for k, v in C.UTILISATION_ANCHORS.items():
    if v["rate"] is not None:
        rows.append(dict(destination=k, rate=v["rate"], anchor_type="official_stated_secondary", basis=v["basis"], source=v["source"], verified_primary=v["verified_primary"]))
pd.DataFrame(rows).to_csv(os.path.join(CLEAN, "utilisation_anchors.csv"), index=False); print(pd.DataFrame(rows)[["destination","rate","anchor_type"]])
