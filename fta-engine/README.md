# India FTA Net Savings Engine (pilot: UAE CEPA + Australia ECTA, trade year 2025)

Question: how much tariff money do Indian exporters leave unclaimed by not using FTA preferences?
Everything here runs with plain Python - **no Claude/LLM, no running service**. Committed `data/clean/*.csv` mean the full analysis reproduces even if every external source is down.

## Run
```bash
pip install -r requirements.txt && sudo apt-get install poppler-utils   # pdftotext
bash run_all.sh                       # recompute from committed data (offline)
REFRESH=1 COMTRADE_KEY=xxxx bash run_all.sh   # re-download exports + tariffs (free Comtrade key from comtradeapi.un.org)
open out/dashboard.html               # static dashboard, no server
streamlit run app.py                  # interactive (sliders for compliance cost, utilisation, free-zone exclusion)
```
Outputs (`out/`): `FTA_savings_workbook.xlsx` (calc workbook, all dashboards' data), `country_level_report.md`, `product_level_opportunities.csv`, `sector_savings.csv`, `data_quality_report.md`, `validation_results.csv`, `dashboard.html`.

## Pipeline
`src/fetch_comtrade.py` (India exports HS6, cached) -> `src/fetch_abf_tariff.py` (Australia MFN, official ABF Customs Tariff) -> `src/parse_uae_annex2b.py` (UAE CEPA Annex 2B, official PDF) -> `src/utilisation.py` -> `src/engine.py` -> `src/validate.py` -> `src/reports.py`. All assumptions are in `config.py`.
Every product row carries: source URLs, retrieval timestamp (tariff files), MFN/pref basis, formula text. Raw HTTP responses are cached with `.meta.json` sidecars (URL, timestamp).

## Definitions (never mixed)
gross = value x (MFN% - pref%) | **theoretical** (assumes the goods qualify; origin NOT verified) | net = gross - compliance cost (scenario % of trade value, **illustrative parameter**) | realised/uncaptured = gross x official-or-proxy utilisation anchor (**national**, applied uniformly) - never shipment-level.

## Agreement status (verified Dec 2026)
UAE CEPA in force 1 May 2022; Australia ECTA in force 29 Dec 2022; UK CETA in force **15 Jul 2026** (not applicable to 2025 trade); EU FTA **signed 16 Dec 2026, not in force** - excluded.

## Not accessible from the build environment / manual upload slots
- WITS (Cloudflare bot block), ITC MacMap (registration), WTO TTD (API key), ITC TradeMap (login), DGCI&S shipment data, destination customs preferential-claim statistics: **drop CSV exports into `data/manual/`** (see `data/manual/hs_concordance.csv` for the format of a manual bridge file). Product-level utilisation and rules-of-origin parsing are the two biggest gaps - see `out/data_quality_report.md`.
- Credentials needed: `COMTRADE_KEY` only (free). Optional: WTO API key, MacMap login.
