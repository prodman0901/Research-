# Data quality & assumptions report
Generated 2026-12-27T20:15:59Z - trade year 2025 - markets: UAE, Australia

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
| HIGH | Origin eligibility UNVERIFIED for all lines | 7502 | Product-specific rules of origin / RVC thresholds not parsed. 'Gross opportunity' is an upper bound on what qualifying goods could save. |
| HIGH | Product-level utilisation unavailable | 7502 | Only national anchors exist: AUS 84% (secondary report of Dept of Commerce); UAE ~20% = derived proxy (COO-backed exports / total exports). Applied uniformly to all lines. |
| HIGH | Compliance costs are scenario parameters, not sourced data | 3 | {'low': 0.1, 'base': 0.25, 'high': 0.5} % of preferential trade value (config.py). Replace with surveyed costs when available. |
| MEDIUM | UAE MFN baseline is the Annex 2B base rate (Dec 2021) | 4251 | Not re-verified against the current GCC tariff; later GCC amendments may differ |
| MEDIUM | UAE duty base is CIF; Comtrade exports are FOB | 4251 | CIF uplift set to 0.0 -> UAE savings slightly understated |
| MEDIUM | Australia preference assumed 0% on every line | 3251 | Based on the Indian Commerce Ministry statement of 100% line elimination; ECTA line schedule not machine-verified. Also India may qualify for 'DC' developing-country MFN rates on some lines (not applied) |
| MEDIUM | Free-zone / re-export distortion (UAE) | 103 | Chapters 27 and 71 are 40% of UAE-bound exports; much is bonded/free-zone/re-exported where duty is not paid. See sensitivity column excl_ch27_ch71 |
| MEDIUM | Tariff quotas / specific duties | 41 | AU compound/specific duties and UAE tariff-reduction lines are flagged; not valued |
| INFO | HS edition bridge | 2 | Only HS2022 8517.13/8517.14 -> 8517.12 mapped (data/manual/hs_concordance.csv). Other edition mismatches stay unmatched |
| INFO | Agreements not in pilot | 2 | EU: India-EU FTA signed 16 Dec 2026; NOT in force (expected 2027). Excluded: no preferential tariff applies in trade year 2025.; UK: India-UK CETA in force from 15 Jul 2026. Not applicable to trade year 2025; add when a complete post-July-2026 year exists. |
| INFO | Blocked / unavailable sources | 4 | WITS (Cloudflare 403), MacMap (registration/403), WTO TTD (API key), ITC TradeMap (login). Manual-upload slot: data/manual/ |
| INFO | Automated validation checks failing | 0 | 12 checks, see out/validation_results.csv |

## Utilisation anchors used

- UAE: 20.4% (derived_proxy) - USD 19.87bn COO-backed exports / USD 97.5bn total India exports to UAE (May-2022..Feb-2025, approx. month weights). Source: PIB press release (COO count/value, secondary) + UN Comtrade. Primary source verified: False
- AUS: 84.0% (official_stated_secondary) - Share of Indian export value using ECTA preference since implementation (Dept of Commerce, Aug 2025). Source: Business Standard / Tribune reporting of Dept of Commerce statement (secondary; primary PIB/Parliament reply not retrieved). Primary source verified: False

## Sources
- Exports: UN Comtrade API (https://comtradeapi.un.org/), reporter India 699, HS6 annual, FOB
- UAE tariff: India-UAE CEPA Annex 2B PDF (see data/clean/uae_cepa_schedule.csv source_url)
- Australia MFN: ABF Customs Tariff Schedule 3 (https://www.abf.gov.au/importing-exporting-and-manufacturing/tariff-classification/current-tariff/schedule-3)
- Entry into force: DFAT (ECTA), MoET/PwC (CEPA), press/PIB (UK CETA 15 Jul 2026; EU signed 16 Dec 2026)