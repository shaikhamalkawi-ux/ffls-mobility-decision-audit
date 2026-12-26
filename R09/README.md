# R09 — When Is Information Sufficient? Sharp Fuzzy Decision Certificates under Partial Observations

Conference research release, 27 December 2026. R09 adds an exact linear-time partial-prefix projection, fixed-support acquisition frontier, and exploratory nested joint calibration over the same chronological cohorts as R08. It preserves R08's four theorems and prior operational evidence.

## Reproduction
The prior R07/R08 source and authorized data archive is needed; no raw data are redistributed here. Use the original archive's directory containing `code/run_r06.py`, `code/run_labelled.py`, and `results/r06_*_metadata.json`. Environment: Python 3.12, NumPy, pandas, SciPy, scikit-learn 1.8.0, matplotlib.
```sh
python R09/code/run_r09.py --baseline /path/to/R07 --out results
python R09/code/run_nested.py --baseline /path/to/R07 --out results
python R09/code/test_frontier.py
python R09/code/render_frontier.py --results results --out app
```
See [PROTOCOL.md](PROTOCOL.md). Aggregates are in the public results directory and [interactive application](https://shaikhamalkawi-ux.github.io/ffls-mobility-decision-audit/). Previous [operational audit](https://shaikhamalkawi-ux.github.io/ffls-mobility-decision-audit/r07_operational.html).

## Key findings
- Fixed-support prefix observation gives narrower feasible bounds but no energy decisions on 1,815 days, even with all independent prefix labels.
- Exploratory stage-specific nested joint support (static nominal 90%): 602/1,815 issued, zero observed errors; 1,732 stop containments, 1.754 mean queries, loss 0.1846 under d=0.25 and query cost=0.01. Direct Ridge and CQR attain lower loss (0.1036 and 0.1196) but 27 and 9 observed errors respectively.
- Adaptive nested joint support: 262 issued, zero observed errors, 1,813 stop containments. On the 360 bike weeks, static nested support issues 126 decisions, including 51 single-class Philadelphia weeks; none observed wrong.
- Zero observed errors is not a population guarantee; empty feasible supports defer. Prediction bands require assumptions, retrospective query availability is not proof of real-time feasibility, and nominal calibration is not a guarantee under temporal drift.

## Reproducibility boundary
No new source dataset or raw records are posted. Per-period outputs and the prior data archive are retained privately. All public numerical exports are cohort-level aggregates. Code follows the repository's existing licensing terms.

## Reusable toolkit and exact-input manifest (v1.0.0)
The independent [cross-domain toolkit](../toolkit/README.md) ships six synthetic examples and a standard-library Python API. The [historical adapter](../toolkit/historical_baseline/README.md) supplies the required baseline modules, split metadata, named prepared-input hashes and a validator; the private inputs themselves are not published. The original R09 results are unchanged.
