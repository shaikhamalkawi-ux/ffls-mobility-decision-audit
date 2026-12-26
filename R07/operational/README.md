# 131c FFLS2 Ephrem — R07 operational evidence intake
Status: acquisition and key audit only; R06 is immutable. No new model fitting, outcome comparison, paper edit, app edit, or GitHub release.

## Source 1 — Elexon Insights/BMRS, independent publishing source from the NESO generation input
- https://bmrs.elexon.co.uk/system-prices
- https://bmrs.elexon.co.uk/detailed-system-prices
- API daily settlement-price documentation: https://bmrs.elexon.co.uk/api-documentation/endpoint/balancing/settlement/system-prices/%7BsettlementDate%7D
- BOALF: https://bmrs.elexon.co.uk/api-documentation/endpoint/datasets/BOALF/stream
- Raw daily DISEBSP January 2024: 1,488 distinct half-hourly UTC starts; all match NESO cost + volume keys and overlap the first calendar month of R06's holdout.
- One-day BOALF request 2024-01-01T00:00Z to 2024-01-02T00:00Z (inclusive endpoint semantics): 4,217 archived records, including possible repeated/amended instructions and endpoint boundaries; not 4,217 independent decisions.
- 4,992 bid volume rows and 4,992 offer volume rows for the settlement day; rows may include zero volumes and are not independent accepted actions.
- Detailed stack for 2024-01-01 SP25: 25 bid and 4 offer records; raw volume, original and final prices, acceptance IDs, and loss-adjusted cost fields. Settlement summary included. These records reflect calculated/indicative settlement data; no claim about final invoices.
- MID market index: 2,976 published provider rows over the requested interval, 1,489 distinct keys including endpoint boundary; 1,488 keys match the DISEBSP pilot. Two providers, not two independent experiments. Verify per-period eligibility, availability and provider weighting before monetary comparisons. MID is a short-term market index, not necessarily a decision-time executable price.
- Source responses preserved as gzip-compressed original bytes, documentation and URL/hash manifests included. Pilot only: Elexon coverage not yet acquired for all 2021–2026 dates. Review Elexon reuse terms before any public redistribution.

## Source 2 — NESO paired balancing costs and volumes
- https://www.neso.energy/data-portal/daily-balancing-costs-balancing-services-use-system
- https://www.neso.energy/data-portal/daily-balancing-volume-balancing-services-use-system
- CKAN packages d13d78fc-60d9-4f4d-87b6-e25a20f669c0 and 252b7bd1-7452-41bf-9b60-540cb1c0751a; original metadata and file URLs/hashes preserved.
- 7 fiscal cost files and 7 fiscal volume files: 117,565 unique settlement-period keys each and exact inner-key match. UTC starts 2020-03-31 23:00 to 2026-12-15 23:30. Includes the official report of missing periods. 2026 file partial.
- UK settlement days mapped from Europe/London local midnight with elapsed half-hours; not assumed to be UTC dates. 35,076 matched unique UTC periods out of 35,088 expected for 2024–2025; 725 of 731 R06 GB test UTC dates have all 48 matched periods. 6 dates incomplete; do not fill them.
- Actual reported system-wide cost categories and service volumes (volume columns MWh). Exact cost denomination/component accounting and potential signed amounts must be confirmed with NESO's source definitions before computing monetary totals; do not sum or call an individual error cost from aggregate balancing categories alone.
- NESO is also the R06 GB generation provider, so not a new geography or entirely independent physical system. Elexon is a distinct publication channel for the same GB market. NESO Open Data licence details are recorded in package metadata.

## 35-series examination (no private source copied or redistributed)
- 35a Algram n mahdi thesis: magnetic and chemical measurements, not operating action plus realized error cost.
- 35b Tayel n karak: R19R14 executed-assay report explicitly historical replay, no prospective validation, cost or net assay savings. R19R23 allocation report explicitly retrospective, no new independent field validation.
- 35c Sahab n: environmental monitoring/chemical assay data; no verified operator action and realized error cost in reviewed directory inventory.
- 35e Sylwia n: 35e SC10-EP1 workflow validation memo (7 Dec 2026, document 17oJwZ23Agzw2Hivy_UhItrouyfMYgdp1cGxOKuYH2nc) explicitly distinguishes published tariff/quote from paid invoice; proposed shadow-mode records are empty, and no new lab trial started. Public tariff feasibility archive catalogued but not re-used. No actual financial saving established. Avoid scope duplication with active 35 papers; no reuse without a distinct research question and relevant rights.

## Proposed scientific extension, not a result
Preserve the R06 wind-share certificate as a conditional reconstruction result. For a distinct operating contract, pre-specify actual late-day system short/long outcomes from net imbalance or accepted action volume. Use only pre-cutoff observable information in models; post-cutoff action and prices are outcomes/evaluation weights only. Compare same-information baselines, temporal blocks, price-aware loss, coverage by regime, and cost sensitivity. A policy's counterfactual error cost is not observed just because market prices and realized operator actions are available. A documented exposure replay for a defined volume and appropriate benchmark price can be called estimated/modelled—not actual savings. Prospective operator policy validation and participant-specific schedules, settled cashflows or suitable counterfactual are still needed for realized policy-specific error costs. If the actual action labels cannot support the mass-certificate task, report a negative result and leave the primary claim unchanged.

The audit script expects a sibling R06/results/r06_energy_intervals.csv for the exact R06 date match; raw data and other source checks are contained here. Data acquisition and analysis audit separated. Date: 2026-12-26.
