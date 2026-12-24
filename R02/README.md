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
