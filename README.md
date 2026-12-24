# Interval-Mass Decision Certificates for Fully Fuzzy Linear Systems — R03
R03 extends R02 with an independent Boston Hubway source, nine pooled train→test combinations, three month-specific local models, a DC workday sensitivity and exact positive interval-total certificates. Historical research demonstration, not prediction or operational advice.

## Reproduce from R03
1. python code/fetch_data.py verifies UCI; python code/aggregate_divvy.py /path/to/archives --download and python code/aggregate_boston.py /path/to/archives --download reproduce official-source aggregates (pandas). See manifests and source terms. No trip-level data are distributed.
2. python code/audit_r03.py computes all 19,830 systems and 297,450 decision queries using exact fractions, regenerating analytical results and app evidence.
3. python code/test_band_theorem.py checks arbitrary-box boundaries; node code/test_browser.js verifies 2,677,050 categorical matches; python code/plot_r03.py regenerates the figure (pandas, matplotlib).
4. python -m http.server 8000 --directory docs serves the app. On GitHub the root docs/ is the live application; audit_r03.py recreates the R03/docs/ evidence locally.
5. Live app: https://shaikhamalkawi-ux.github.io/ffls-mobility-decision-audit/

Results: at 75% and positive coefficient/RHS stress, local pooled systems yield 25/21 rectangular issues/errors, 42/29 exact-total, 27/21 ±20% band. Boston local monthly inversion MAE worsens from 22.14 to 41.33 percentage points. Band is a declared stress, not measured uncertainty. All configurations, including negative results, are retained.

UCI Bike Sharing is CC BY 4.0 (DOI 10.24432/C5W894). Chicago Divvy and Boston Hubway source terms apply; derived study evidence only. CC0 applies to original code, not source records or provider data.

Prior release: R02/ (preserved).
