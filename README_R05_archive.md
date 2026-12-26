# R05 — Forecast-conditioned FFLS decision audit: mobility and energy
**Research evidence, 25 December 2026.** R04 remains archived via the previous commit and docs/r04.html. This is a research benchmark, not a live forecast service.

## What changed
- Independent operator source: National Energy System Operator (NESO), Historic GB Generation Mix. Complete 2021–2025 UTC half-hour wind/solar data (87,648 slots), plus a daily 06 UTC exploratory partition with an additional 358 held-out complete days through 24 Dec 2026 (104,832 selected slots in all).
- Time-separated modern Chicago/Boston tests from 48 validated monthly archives, 20,779,214 retained trips, no raw ride IDs distributed. Incomplete NYC 2024–25 is excluded; all R04 historical NYC/Philadelphia and other experiments remain intact.
- Exact signed composition-error decomposition: total-mass error and realized-vs-fitted class profile drift, each divided by the class-profile separation. Seven-day GB inverse is nearly singular (condition number 1171.24); the physical daily cutoff improves this to 6.85. The pooled inverse equals the historical prior; unclipped errors expose the severe instability.
- Primary FFLS settings (.10/.10, .75, nominal .90) issue no decisions in any of the four added cases. Direct ridge has lower MAE, and sensitivity with admitted fuzzy candidates can still yield wrong issues. No superiority, operational value, or conditional coverage guarantee is claimed. The daily experiment was specified after the weekly failure, not independently preregistered; 2026 is an additional time period. OPSD Germany was unavailable (official endpoint HTTP 503).

## Reproduce
Enter the versioned R05 folder first. Use Python 3, dependencies in requirements.txt, and Node.js. All study aggregates are included; model predictions are exact F rational calculations except fitted ridge and bootstrap.
```sh
python code/forecast_r05.py
python code/forecast_r05_diurnal.py
node code/test_forecast_browser.js r05_decisions.csv
node code/test_forecast_browser.js r05_diurnal_decisions.csv
```
The R04 forecasts can be regenerated with code/forecast_r04.py (see README_R04.md). Running it resets the app index to R04; rerun both R05 scripts after it. Exact test rows regenerate from the aggregate inputs. Main paper/SI/LaTeX and comprehensive row-level evidence are versioned separately in Drive. The app is historical and only uses frozen fitted parameters and the observed early aggregate for predictions. The previous-period comparator assumes previous-period labels are available. The app's internal JSON schema uses "week", "weekday" and "weekend" for compatibility; for GB 06 UTC these mean date, early portion and later portion.

## Source / terms
NESO: https://www.neso.energy/data-portal/historic-generation-mix — **Supported by National Energy SO Open Data**. https://www.neso.energy/data-portal/neso-open-licence . Data as published, including provider cleansing; transmission solar may be in OTHER. WIND + WIND_EMB and SOLAR are reported categories, not an exhaustive national renewable total. One integer tick = 0.5 MWh. The exact source URL and source SHA-256 are in data/neso_gb_manifest.json. To regenerate from raw CSV: use code/aggregate_energy_r05.py and code/aggregate_energy_diurnal.py, passing the original snapshot. The original downloaded CSV and selected slots are saved in Drive; neither is necessary to replay forecasts from daily aggregates.

Mobility: Citi Bike, Indego, UCI, Divvy and Bluebikes source links and terms in README_R04.md. Study aggregates and original methodology only; raw trip archives and private ride keys are excluded. Code is CC0 as before; provider terms and NESO attribution apply to data, not CC0. No endorsement is implied.

See R05/ENERGY_PROTOCOL_R05.md and R05/ENERGY_DIURNAL_EXPLORATORY_PROTOCOL.md for frozen and exploratory study designs; results/r05_* for numerical summaries and QA. The previous R04 information contract and limitations remain.
