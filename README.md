# Mass-Conditioned Decision Certificates for Fully Fuzzy Linear Systems (R02)

Independent out-of-time bike-sharing studies: Washington, DC (UCI 2011–2012), and Chicago (official Divvy 2018–2019; 7,421,086 source trips). A weekday-only DC sensitivity uses overlapping observations; it is not an independent third dataset.

## Reproduce
From the R02 directory:
1. `python code/fetch_data.py` obtains and checks the UCI archive. `python code/aggregate_divvy.py /path/to/official_archives --download` obtains any missing Chicago archive, checks its recorded SHA-256, and reproduces the study daily aggregate. Requires pandas.
2. `python code/audit_r02.py` runs the exact rational solver and writes all study certificates, summaries and app data.
3. `python code/test_theorems.py`, `node code/test_browser.js` and `python code/plot.py` (matplotlib); `python code/supplement_tables.py` rebuilds LaTeX tables.
4. `python -m http.server 8000 --directory docs` launches the app locally.

## Results
4,320 systems including weekday sensitivity, 12,960 decision rows, 129,600 Python/JS categorical comparisons, 13,952 analytic/boundary checks. The 92 primary held-out weeks are not independent scenario rows. At genuine FFLS scenarios and t=.75, rectangular vs mass-conditioned decisions are DC 3/3 vs 6/5, Chicago 8/5 vs 12/5 (issued/error). Exact-core gate issues none. The conditional gate is not a predictor; seasonal priors are more accurate than center inversion. See PROTOCOL.md, manuscript and supplementary evidence.

## Data terms
UCI Bike Sharing, Hadi Fanaee-T, DOI https://doi.org/10.24432/C5W894, CC BY 4.0. Chicago source: https://divvybikes.com/system-data; source agreement https://divvybikes.com/data-license-agreement. The Chicago source remains available from the provider; no trip-level records are redistributed. Derived aggregate evidence is included as part of the non-commercial analytical study, not a stand-alone dataset. The CC0 code license does not change source-data obligations.

## Previous R01 release (preserved)
# Cross-Arithmetic Decision Audit for Fuzzy Mobility Demand (R01)

A reproducible research demonstration of arithmetic-conditioned fuzzy linear system admissibility, threshold decisions, and empirical validation using the Capital Bikeshare daily rental records (2011–2012).

## Reproduce
- Python 3.10+; standard library for the audit; matplotlib for the supplementary figure.
- Run `python code/fetch_data.py` to obtain the original UCI file and verify the exact archive and CSV SHA-256.
- Run `python code/audit.py` to produce all certificate records and scenario summaries.
- Run `node code/test_browser.js` (Node 18+) for independent Python/JavaScript decision checks.
- Run `python code/plot.py` for the paper figure.
- To use the demonstration locally: `python -m http.server 8000 --directory docs` then open http://localhost:8000/.

## Scientific boundary
42 complete five-working-day weeks in 2011 establish historical coefficients. The 41 eligible weeks in 2012 are evaluated with no test labels in fitting. The 4×5 primary grid and exploratory 2×5 finer coefficient-scale extension produce 1,230 systems and 3,690 threshold audit rows. The RHS uncertainty levels are declared stress scenarios, not calibrated measurement uncertainty. Arithmetic agreement certifies only the specified support predicate, not real-world accuracy. A historical-share baseline substantially outperforms unmodified center inversion in this demonstration; the decision gate does not establish an improved demand estimator.

## Public demonstration
https://shaikhamalkawi-ux.github.io/ffls-mobility-decision-audit/

## Data attribution
Hadi Fanaee-T (2013), Bike Sharing [Dataset], UCI Machine Learning Repository, https://doi.org/10.24432/C5W894 (CC BY 4.0, https://creativecommons.org/licenses/by/4.0/). Fanaee-T and Gama, Progress in AI 2:113–127 (2014), doi:10.1007/s13748-013-0040-3. The application includes derived public weekly aggregates, not individual trip records. Original data and derived aggregates are subject to the source attribution requirements, not to the code's CC0 designation.

Original project code: CC0 1.0 Universal (see LICENSE). No guarantee of physical correctness, fitness for operational deployment, or predictive superiority.
