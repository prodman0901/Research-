#!/usr/bin/env bash
# Reproduce everything. No Claude/LLM needed. Requires: python3 (pandas, openpyxl, plotly, tabulate, streamlit), pdftotext (poppler-utils).
# Network steps are cached in data/raw; if a source is unreachable, the pipeline reuses cached/committed data/clean files.
set -euo pipefail; cd "$(dirname "$0")"
export COMTRADE_KEY="${COMTRADE_KEY:-}"    # free key: https://comtradeapi.un.org  (only needed to re-download exports)
if [ "${REFRESH:-0}" = "1" ]; then
  python3 src/fetch_comtrade.py 2022 2023 2024 2025 || echo "Comtrade refresh failed; using committed data/clean/trade_flows_hs6.csv"
  python3 src/fetch_abf_tariff.py        || echo "ABF refresh failed; using committed data/clean/au_mfn_tariff.csv"
  python3 src/parse_uae_annex2b.py       || echo "UAE parse failed; using committed data/clean/uae_cepa_schedule.csv"
fi
python3 src/utilisation.py && python3 src/engine.py && python3 src/validate.py && python3 src/reports.py > logs/reports.log
echo "Done. Outputs in out/ ; dashboard: open out/dashboard.html  or  streamlit run app.py"
