# R11 — Practitioner mode and three real decision walkthroughs

R11 (27 December 2026) extends R10's explanatory evidence and interface, **not** the underlying benchmark. The five theorems, models, splits, aggregate results, seven authors, 41 references, six tables and two figures are unchanged. The conference PDF remains eight IEEEtran US-Letter pages without a supplement.

- [Table calculator — no JSON required](https://shaikhamalkawi-ux.github.io/ffls-mobility-decision-audit/r11_practitioner.html): enter class names, whole-period lower/upper masses, optional measured partial class amounts, the known partial total, full-period total bounds, target and threshold. A blank observation is unknown; measured zero is distinct. Choose a historical case and stage, or enter custom values. Calculate, review the conditionally feasible interval, download an input-and-result CSV report, or choose Print / Save PDF in the browser. The PDF workflow uses the browser's print dialog, not a server-side PDF service.
- [Three dated historical walkthroughs](https://shaikhamalkawi-ux.github.io/ffls-mobility-decision-audit/r11_cases.html): two one-query directional certificates and an explicit nonempty terminal deferral after two queries. Case-stage links prefill the calculator.
- [R10 archive](../R10/README.md) · [R09 evaluation](../R09/README.md) · [original reference toolkit v1.0.0](../toolkit/README.md).

The calculator solves a deterministic geometric problem given credible user-supplied supports; it does not estimate bounds from raw measurements or promise unconditional statistical coverage. It differentiates above, below, defer and infeasible. No user inputs are sent off-device. CSV text is escaped and text that starts with a spreadsheet formula marker is protected against formula interpretation.

## New real teaching case: 5 January 2026, Great Britain
At noon UTC, the observed solar/wind/gas total was 397,368.5 MWh. The question is whether the full-day wind share among these selected sources exceeds 40%. The existing R09 static nominal 90% nested-support path gives:

| Stage | New measured partial class mass | Feasible wind share | Action |
|---|---:|---|---|
| 0 | None | 0.0–96.0% | Defer |
| 1 | Wind 142,280.5 MWh | 15.2–53.9% | Defer |
| 2 | Solar 13,756 MWh | 15.9–51.5% | Defer |

Full-day observed share = 264,068 / 830,381 MWh = 31.8008%. The terminal interval contains the realized share but still crosses 40%; knowing the final outcome retrospectively cannot justify an earlier directional certificate. Fixed forecast after the same queries: 14.7–73.6%, still defer. Bounds round outward. It is the first chronological nonempty terminal deferral after two queries in GB-2026's archived R09 static nominal 90% nested joint policy; the selection rule does not filter on realized coverage or truth. The two R10 case records are preserved byte-for-byte as JSON objects. These are retrospective instructional selections, not a new independent performance estimate or field-deployment demonstration.

## Public reproduction and validation
From the repository root:
```sh
python R11/code/verify_cases.py
node R11/code/test_practitioner.js
```
Both reproduce 20 full-precision endpoints (10 certificates across three cases and fixed-support comparators), maximum discrepancy 1.11e-16. JavaScript additionally checks form validation, blank versus zero observation, inconsistent/infeasible support, and report CSV escaping. The table input calculation uses the unchanged reference kernel (docs/frontier.js). The CSV is directly downloadable; use the browser's print dialog to save the report as PDF.

R11 extraction, requiring authorized R07 and R09 private archives and the public R10 JSON:
```sh
OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 python R11/code/extract_defer_case.py --baseline /path/to/R07 --r09 /path/to/R09 --r10-cases R10/results/r10_cases.json --out R11/results
```
Same historical HGB settings and scikit-learn 1.8.0; model extraction rebuilt only the GB-2026 cohort's necessary fitted terms. Seven R09 archive rows match (max width discrepancy 1.11e-16); independent normalized LP reproduces eight endpoints, max error 1.11e-16. [Case inputs](results/r11_cases.json), [fingerprints](results/input_fingerprints.json), [QA](results/verification.json). No hourly generation or individual trip records are published. Source attribution: NESO Historic Generation Mix, Supported by National Energy SO Open Data (NESO Open Data Licence); Chicago Divvy System Data. Original software code CC0; derived third-party quantities retain source attribution/terms.

No DOI until conference acceptance. R09/R10 and GitHub toolkit release v1.0.0 are preserved.
