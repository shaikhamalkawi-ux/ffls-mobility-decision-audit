# R07 — Cost-aware decision certificates
**Research benchmark, 26 December 2026.** R06 results and inputs are inherited without refitting. This release adds operationally observed signed imbalance volumes, accepted offer/bid volumes, reported imbalance cost shares and a specified settlement-spread exposure proxy from NESO and Elexon in Great Britain. Both publishers cover the same system; they are not independent power grids.

The exact finite-action minimax-regret theorem and sharp share support are distinct from empirical forecast utility. At primary deferral loss 0.25 the long-horizon mass-box certificate always defers in the operational holdouts. The exploratory 2-hour accepted-volume experiment also has two out-of-support wrong issues among 184 dates. The more permissive deferral-cost sensitivity favors some direct/persistence baselines; these results are retained. Do not interpret normalized loss or proxy-weighted loss as paid or saved money.

## Reproduction
The complete private R07 Drive release contains frozen R06 generation inputs, original NESO and Elexon responses, provenance manifests, code, row-level results, manuscript and supplement. The public repository contains code and aggregate results only; acquire original data from the official providers subject to their terms. Use the archived inputs `data_r06/GB_hourly.csv` and `data_r06/GB_2026_hourly.csv` from the full package and the `operational/raw` layout and manifests in that package. The official Elexon acquisition script is provided. For authorized reproductions using those inputs, from the R07 directory:
```bash
python -m pip install -r requirements.txt
python code/operational_r07.py NESO
python code/operational_r07.py Elexon
python code/operational_r07.py NESO near
python code/operational_r07.py Elexon near
python code/prefix_operational_r07.py NESO
python code/prefix_operational_r07.py Elexon
python code/intersect_operational_r07.py
python code/summarize_operational_r07.py
python code/verify_operational_r07.py
python code/verify_source_r07.py
python code/build_operational_app.py
node code/test_operational_app.js
```
Protocol order: PROTOCOL_R07, NEAR_HORIZON_PROTOCOL (exploratory), PREFIX_BASELINE_PROTOCOL, HYBRID_PROTOCOL (post-primary exploratory). The audit uses UTC date cutoffs, revised historical observations, not a live publication-vintage replay. The 2026 Elexon 89-day period is descriptive. For app rebuild, use the full R07 directory (including docs).
Data source attribution: [NESO Data Portal](https://www.neso.energy/data-portal), [Elexon Insights Solution API](https://bmrs.elexon.co.uk/api-documentation), [Elexon BSC terms](https://www.elexon.co.uk/). The public aggregate application is at [Ghassan Malkawi — interactive application](https://shaikhamalkawi-ux.github.io/ffls-mobility-decision-audit/). No trading or dispatch recommendation, financial savings estimate, or prospective safety guarantee is made.
