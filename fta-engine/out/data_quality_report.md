# Data quality & assumptions report
Generated 2026-12-29T00:11:46Z - trade year 2025 - markets: UAE, Australia

## Status of agreements

- **India-UAE CEPA** - OPERATIONAL, in force 2022-05-01 (PWC/Deloitte/PIB notes; MoET agreement page)
- **India-Australia ECTA** - OPERATIONAL, in force 2022-12-29 (DFAT: entered into force 29 Dec 2022)
- **EU** - India-EU FTA signed 16 Dec 2026; NOT in force (expected 2027). Excluded: no preferential tariff applies in trade year 2025.
- **UK** - India-UK CETA in force from 15 Jul 2026. Not applicable to trade year 2025; add when a complete post-July-2026 year exists.

## Issues log

| Severity | Issue | Count | Detail |
|---|---|---|---|
| MEDIUM | AUS: export lines without a usable tariff rate | 21 | USD 0.01bn (0.2% of exports) not valued; savings understated for these lines |
| INFO | AUS: lines where HS6 maps to several tariff lines with different rates (simple average used) | 247 | No HS8 export weights available; rate is the unweighted mean of national lines |
| MEDIUM | UAE: export lines without a usable tariff rate | 205 | USD 0.56bn (1.5% of exports) not valued; savings understated for these lines |
| INFO | UAE: lines where HS6 maps to several tariff lines with different rates (simple average used) | 25 | No HS8 export weights available; rate is the unweighted mean of national lines |
| HIGH | Origin compliance of actual exporters unverifiable | 7502 | UAE: official PSR parsed (138 of 139 table entries; entry 33, HS 2201/2202 etc., not parsed - falls back to chapter rule). Whether an exporter's inputs meet the tariff-shift/value-add test is not observable, so gross is an upper bound. |
| MEDIUM | ECTA rules: Annex 4B lists only chapters 1-22, 41, 43, 47, 52, 71, 72; everything else uses the General Rule | 3251 | Annex 4B is HS2017, trade data HS2022: a few renumbered lines may fall to the general rule wrongly. General Rule = CTSH + QVC 35% (build-up) / 45% (build-down). |
| HIGH | Product-level utilisation unavailable | 7502 | Only national anchors exist: AUS 84% (secondary report of Dept of Commerce); UAE ~20% = derived proxy (COO-backed exports / total exports). Numerator verified at PIB 18-Feb-2025. Applied uniformly to all lines; supply data/manual/utilisation_by_hs.csv for product-level. |
| HIGH | Compliance costs are scenario parameters, not sourced data | 3 | {'low': 0.1, 'base': 0.25, 'high': 0.5} % of preferential trade value (config.py). Replace with surveyed costs when available. |
| MEDIUM | UAE MFN baseline is the Annex 2B base rate (Dec 2021) | 4251 | Not re-verified against the current GCC tariff; later GCC amendments may differ |
| MEDIUM | UAE duty base is CIF; Comtrade exports are FOB | 4251 | CIF uplift set to 0.0 -> UAE savings slightly understated |
| INFO | Australia ECTA preferential rate VERIFIED at source | 3251 | ABF Schedule 10A (Indian originating goods): all rates Free except 260 listed subheadings (alcohol, tobacco, fuels, some steel); ad-valorem exception rates valued, specific duties unvalued. MFN may be lower where India qualifies for developing-country rates (not applied). |
| MEDIUM | Free-zone / re-export distortion (UAE) | 103 | Chapters 27 and 71 are 40% of UAE-bound exports; much is bonded/free-zone/re-exported where duty is not paid. See sensitivity column excl_ch27_ch71 |
| MEDIUM | Tariff quotas / specific duties | 41 | AU compound/specific duties and UAE tariff-reduction lines are flagged; not valued |
| INFO | HS edition bridge | 2 | Only HS2022 8517.13/8517.14 -> 8517.12 mapped (data/manual/hs_concordance.csv). Other edition mismatches stay unmatched |
| INFO | Agreements not in pilot | 2 | EU: India-EU FTA signed 16 Dec 2026; NOT in force (expected 2027). Excluded: no preferential tariff applies in trade year 2025.; UK: India-UK CETA in force from 15 Jul 2026. Not applicable to trade year 2025; add when a complete post-July-2026 year exists. |
| INFO | Blocked / unavailable sources | 4 | WITS (Cloudflare 403), MacMap (registration/403), WTO TTD (API key), ITC TradeMap (login). Manual-upload slot: data/manual/ |
| INFO | Automated validation checks failing | 0 | 18 checks, see out/validation_results.csv |

## Utilisation anchors used

- UAE: 20.4% (derived_proxy) - USD 19.87bn COO-backed exports / USD 97.5bn total India exports to UAE (May-2022..Feb-2025, approx. month weights). Source: PIB press release 18 Feb 2025 PRID 2104450 (COO count and value; fetched & read) + UN Comtrade denominator. Primary source verified: True
- AUS: 25.0% (official_stated_secondary) - Midpoint of RBI Governor's reported 20-30% of eligible exports using FTA benefits (Nov 2026, press report). A 84% ECTA figure (Dept of Commerce via press, Aug 2025) conflicts and is NOT used.. Source: Press report of RBI Governor remarks (secondary); conflicting 84% figure: Business Standard/Tribune. Primary source verified: False

## Sources
- Exports: UN Comtrade API (https://comtradeapi.un.org/), reporter India 699, HS6 annual, FOB
- UAE tariff: India-UAE CEPA Annex 2B PDF (see data/clean/uae_cepa_schedule.csv source_url)
- Australia MFN: ABF Customs Tariff Schedule 3 (https://www.abf.gov.au/importing-exporting-and-manufacturing/tariff-classification/current-tariff/schedule-3)
- Entry into force: DFAT (ECTA), MoET/PwC (CEPA), press/PIB (UK CETA 15 Jul 2026; EU signed 16 Dec 2026)