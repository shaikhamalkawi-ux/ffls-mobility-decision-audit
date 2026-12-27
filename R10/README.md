# R10 — Two dated decision walkthroughs (27 December 2026)

R10 makes the R09 research concrete for practitioners without changing its mathematical statements, models, train/calibration/test partitions, thresholds, cohort summaries, authors or bibliography. The eight-page conference paper replaces its synthetic illustrative paragraph with two retrospectively traced decisions from existing real data. They are not additional independent experiments.

| Cohort/date | Target | Known total | One new observed mass/count | Before | After updated support | Fixed after query | Final observed share |
|---|---|---:|---:|---|---|---|---:|
| GB, 2024-01-01 | Wind share of solar/wind/gas, 40% | 212,237 MWh by noon UTC | 170,363.5 MWh wind | 18.0–100.0%, defer | 54.8–91.7%, above | 34.5–91.6%, defer | 73.8% |
| Chicago, 2025-05-12 to 2025-05-18 | Member share, 75% | 100,861 rides through Friday | 66,495 member rides | 51.2–92.5%, defer | 53.5–74.7%, below | 51.2–77.6%, defer | 62.2% |

Interval displays round outward to one decimal percentage point; full-precision values are retained in [case inputs](results/r10_cases.json). The illustrative dates are the earliest chronological R09 static nominal 90% nested joint decisions with exactly one query in the selected GB and modern Chicago cohorts. Selection depends on issuance, not on the observed final outcome; it is deliberately retrospective and does not add evidence of frequency or generalization. Both fixed-support comparators defer, explicitly distinguishing measurement from the update of learned supports. The full-day GB share is **not** share of all grid generation. Historical revision timestamps and real acquisition costs are not established.

[Interactive step-by-step application](https://shaikhamalkawi-ux.github.io/ffls-mobility-decision-audit/r10_cases.html) · [R09 aggregate evaluation](../R09/README.md) · [generic reusable toolkit v1.0.0](../toolkit/README.md)

## Public reproduction

The two cases carry derived class bounds and queried prefix ratios normalized to the observed prefix total W, together with the aggregate totals/outcome. No hourly or trip-level records are published. Calculate the six certificates (two stages and one fixed comparator per case) independently of any private data:
```sh
python R10/code/verify_public_cases.py
node R10/code/verify_public_cases.js
```
Twelve endpoint comparisons in each implementation match the archived-case values to 1.11e-16. Extraction used independent two-objective LPs (12 endpoints; max error 1.11e-16) and validated eight rows of the R09 private outputs (max archived width error 5.55e-17).

For retrieval from the historical models rather than merely certificate replay, obtain the authorized R07 prepared-data archive and R09 private result archive. Use Python 3.12, NumPy 2.3.5, pandas 2.2.3, SciPy 1.17.0 and scikit-learn 1.8.0:
```sh
OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 python R10/code/extract_real_cases.py --baseline /path/to/R07 --r09 /path/to/R09 --out R10/results
```
The extractor reconstructs only the two relevant cohort models and compares selected case output with the original archives, not the complete evaluation. Exact input fingerprints: [provenance](results/input_fingerprints.json). The private inputs remain with their authorized owners. Code follows the repository original-code licence; derived evidence retains NESO and Divvy source terms and attribution. NESO Historic GB Generation Mix: Supported by National Energy SO Open Data (NESO Open Data Licence); Chicago Divvy System Data: https://divvybikes.com/system-data.

The original R09 synthetic demonstration is retained in [archived worked example](results/R09_synthetic_example_preserved.txt). The earlier R09 eight-page paper and aggregate evaluation are unchanged. The v1.0.0 toolkit release is untouched. DOI deferred until acceptance.
