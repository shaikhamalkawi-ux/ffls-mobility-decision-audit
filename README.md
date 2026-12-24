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
