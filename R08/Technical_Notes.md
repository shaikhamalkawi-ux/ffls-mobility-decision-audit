# Technical notes and reproducibility evidence

**From Fuzzy Inversion to Sharp Decision Certificates: Mobility and Power-Grid Balancing**

Conference edition, 26 December 2026. These notes retain the detailed aggregate evidence, protocols and implementation descriptions from the frozen R07 research release. The public repository makes code and aggregate outputs available. References to raw inputs, full row-level intervals and private manifests refer to the preserved private research archive, not to public uploads. See [R07 reproduction instructions](../R07/README.md), the [aggregate application](https://shaikhamalkawi-ux.github.io/ffls-mobility-decision-audit/) and the [operational paired contrasts](../R07/results_r07/paired_loss.csv). No new model results were generated.

# Scope and version lineage

These research notes preserve the frozen generation, mobility and operational experiments underlying the conference paper. They are not a supplementary submission. No analyses have been refit for the editorial release. R05’s original triangular FFLS candidate arithmetic, critical reversal radius, pooled-invariance theorem, sharp fitted scale cap, and signed two-class error-attribution experiments remain archived, not replaced or presented as identical to the present support relaxation. R06 introduces an arbitrary-class profile feasibility polytope, a simplex-tangent bound, and a mass-box projection with jointly calibrated intervals. The scientific question is the value of the information contract. The exact mathematical certificate is conditional on feasibility of the assumed support. The output is retrospective, not operational dispatch, and neither predictive superiority nor error-free deployment is claimed.

The aggregate-primary design is in `PROTOCOL_R06.md`; the additional availability arm is in `LABELLED_EXTENSION_PROTOCOL.md`. They record the order of work: source acquisition and schema clarification; fixed aggregate method including two-class reuse on mobility; negative aggregate-only finding; exploratory target-labelled/all-labelled arm on the same dates; additional frozen 2026 GB temporal check. The further 2026 dates overlap the old R05 two-class audit but not the R06 three-class fitting/calibration/2024–25 tests. There is no prospective preregistration independent of the whole research process. The choice of method/threshold is not made by hiding unfavorable results.

# Source intake, units and exact exclusions

**Great Britain.** The full NESO snapshot (63,559,928 bytes, SHA-256 below) was recovered from R05.

`74dbaebf1c63a6b1fa67ffa6cc37f454404818655b246647b166fc7fa07d8c7a`

Source: [NESO Historic GB Generation Mix](https://www.neso.energy/data-portal/historic-generation-mix/historic_gb_generation_mix). Select DATETIME, SOLAR, WIND+WIND_EMB and GAS; the period 2021–25 gives 87,648 valid half-hour records / 1,826 complete UTC days; Jan 1–Dec 24 2026 supplies 17,184 valid half-hours / 358 days. These are operator estimates/revised series, not exhaustive generation nor true operational release timestamps. No negative/missing selected power or duplicate timestamps occur in included dates. Source terms: [NESO Open Data Licence](https://www.neso.energy/data-portal/neso-open-licence); Supported by National Energy SO Open Data.

**France.** Retrieved directly via ODRÉ API v2.1, dataset `eco2mix-national-cons-def`, query selecting `date_heure,eolien,solaire,gaz`, UTC 2021-01-01 inclusive to 2026-01-01 exclusive. A frozen exact URL is in `data_r06/source_url.txt`; metadata in `rte_metadata.json`. The export was 6,160,026 bytes, 175,296 rows:

> e73efc12a115491001681dd678e5d6b9395f9ce1f9a3c39634d59fe7788f0fff

RTE consolidated/definitive records exclude Corsica and may be revised; the original provider’s open data license is Licence Ouverte v2.0 (Etalab); [RTE dataset metadata](https://odre.opendatasoft.com/explore/dataset/eco2mix-national-cons-def/information/). All 87,648 quarter-hour (:15/:45) records are structurally empty in the three production columns; only :00/:30 are production slots. These are placeholders, not physical zero observations. One half-hour record is missing all three values. The following 11 dates fail the expected exact UTC half-hour grid or numeric quality criterion; no imputation or relabelling:


| Year | Grid-irregular dates | Missing-MW dates | Eligible days |
|:-----|:---------------------|-----------------:|--------------:|
| 2021 | March 28, Oct 31     |                0 |           363 |
| 2022 | March 27, Oct 30     |                0 |           363 |
| 2023 | March 26, Oct 29     |                0 |           363 |
| 2024 | March 31, Oct 27     |                0 |           364 |
| 2025 | March 30, Oct 26     |           Dec 31 |           362 |


The irregular days contain 50 or 46 half-hour timestamp entries near European clock changes after parsing to UTC; the discrepancy is not repaired. Retained 87,120 half-hour records / 1,815 complete days, no missing/negative selected mass on these days. Explicit audit `FR_day_exclusions.csv`. Power converted to MWh using interval duration 0.5 hours; independent pandas grouping checks every hourly aggregation against numpy reshaping. Original and selected data hashes in `r06_intake.json` and `r06_gb2026_intake.json`. Aggregates may be replayed independently of snapshot revisions.

# Mobility lineage and eligibility

Reuse the R05 cohort inputs (study aggregates, not raw IDs): UCI bike daily counts, official historical Divvy Chicago 2018–19, Hubway Boston 2016–17, Citi Bike NYC 2022–23, Indego Philadelphia 2023–25, and recent Chicago/Boston 2024–25. R05 had verified 64,944,876 NYC rides and 3,710,919 Philadelphia retained rides, plus 20,779,214 retained 2024–25 Chicago/Boston rides. Source identifiers, historical processing and archive hashes are in the preserved R05 package and published prior code; selected cohort CSVs are included here. NYC 2024–25 archive intake remains incomplete and is not treated as zero or included. Label class definitions differ: subscriber/customer, registered/casual or long/short pass in Philadelphia. Each eligible week begins Monday and ends Sunday within a calendar year, with seven recorded dates, nonnegative counts, positive class masses and positive observed/future aggregate totals. Each network uses 26 fitting weeks of earlier year and remaining earlier weeks as calibration, except Philadelphia fitting 2023, calibration 2024 and test 2025.


| Cohort       | Fit | Cal. | Test | $\sigma_{fixed}$ | $\sigma_{selected}$ |
|:-------------|----:|-----:|-----:|-----------------:|--------------------:|
| DC           |  26 |   25 |   52 |          0.11866 |             0.14201 |
| Chicago-old  |  26 |   26 |   51 |          0.13417 |             0.16066 |
| Boston-old   |  26 |   25 |   52 |          0.06344 |             0.07732 |
| NYC          |  26 |   25 |   52 |          0.05758 |             0.07552 |
| Philadelphia |  52 |   52 |   51 |          0.12386 |             0.15632 |
| Chicago-2025 |  26 |   26 |   51 |          0.06726 |             0.08824 |
| Boston-2025  |  26 |   26 |   51 |          0.06187 |             0.08319 |


# Mathematical verification and implementation details

The normalization theorem’s variables permit a general observed-cell subset $K$. The code scales $z$ by $W$ so the reciprocal is $v=W/T$. An independent unnormalized oracle instead uses $x/W,Y/W$ and tests a candidate ratio with linear inequality $x_h-\tau\sum_jx_j\le0$ or $\ge0$ via objective minimization in the original feasible set, then bisects. It does not use the normalized transformation. Numerical tolerance is not an exact rational proof. Synthetic tests use seed 20261225; 36 cases per $n=2,3,4,5$, including partial cells and optional direct share constraints, 144 total LP oracle cases, 482 assertion groups. Maximum endpoint disagreement $1.56\times10^{-8}$. Explicit tests cover an exact mass-point case and infeasibility. The real-data oracle evaluates four test-period positions per method per cohort at 90% (80 cases across ten temporal cohorts), and all computed primal witnesses must have residual at most $2\times10^{-7}$. The independent box LP uses $L_j z\le p_j\le U_j z$, sum one and reciprocal bounds; 400 endpoint comparisons for $n=2,3,5,10$ agree within $2.5\times10^{-16}$. For every 2,175 held-out period, a simplex-constrained least-squares solve (enumerating active faces) verifies the stability inequality. Synthetic checks are not natural observations.

**Calibration and features.** In energy, observed bin masses use noon UTC and annual sine/cosine based on day of year; in mobility the same design uses Friday close. Features are log observed total, proportions in all but final observed bin, and annual sine/cosine. Fit-only partition selection ranks $\sigma_{\min}(A_O^0 V)$, where $V$ is an orthonormal null-space basis of the row of ones. Fixed equal-ish reference avoids arbitrary hindsight selection. Ridge uses standardized features and unpenalized intercept, penalty 1, log remaining/observed ratio clipped to fit range for total. Direct regression on target share clips its output to $[0,1]$; no FFLS candidate is repaired. HGB fixed depth 3, 200 iterations, learning rate .05, L2=1, no early stopping, seed 20261225. Profile bands center class-mass-weighted fitted columns and use RMS deviations on fit, floor .01; calibration joint score covers all profile cells and relative total residual. Hybrid adds direct HGB residual (joint radius, not independent marginal calibration). In labelled arm the early bin-by-revealed-class masses divided by known aggregate plus base features are provided to all competing predictors. For each class, HGB predicts unknown mass divided by known aggregate, clamped nonnegative and added to known partial mass. The target-only contract uses zero lower partial mass for hidden classes; unknown mass is full class mass. Joint mass-box calibration combines standardized deviations across all class masses and total forecast. Direct HGB, ridge, mass-point residual intervals, and quantile HGB CQR use independent absolute/quantile residual calibration appropriate to each baseline. For CQR fit .05/.95 quantiles, reorder crossings and calibrate nonnegative interval error; nominal 95% uses the same fitting quantiles with a larger calibration residual rank. No actual response is used in the model at its own test cutoff. Persistence baseline requires a previous-period class label and uses the historical prior if a consecutive prior record is unavailable.

**Score-event and coverage distinction.** When joint event occurs, all actual constraints hold, so the true share must be in the interval; a numerical assertion checks every such event and witness. Multiple score components/rows are not independent. For arbitrary finite calibration sample, exchangeability conditional on fitting yields marginal rank bound, not a selective false-issue guarantee. Empirical point coverage and joint-event coverage differ even when share containment is nearly one. A non-feasible interval is counted as no containment and deferral, not silently filled with $[0,1]$. A feasible full-width interval is counted as containing but offers no discrimination.

# Aggregate-primary results and labelled sensitivity

| Case    | Method      | Test | Contained | Width (pp) | MAE (pp) | Issue/wrong |  Cost |
|:--------|:------------|-----:|----------:|-----------:|---------:|------------:|------:|
| Case    | Method      | Test | Contained | Width (pp) | MAE (pp) | Issue/wrong |  Cost |
| GB      | Prior       |  731 |       666 |       74.8 |    18.67 |         0/0 | 0.250 |
| GB      | Ridge       |  731 |       614 |       62.9 |    18.68 |         0/0 | 0.250 |
| GB      | HGB         |  731 |       629 |       63.9 |    18.69 |         2/0 | 0.249 |
| GB      | Simplex LS  |  731 |       665 |       71.2 |    26.85 |        42/4 | 0.241 |
| GB      | Fixed LS    |  731 |       660 |       70.4 |    27.31 |        47/5 | 0.241 |
| GB      | Persistence |  731 |       650 |       55.8 |    13.70 |      125/11 | 0.222 |
| GB      | Profile LP  |  731 |       731 |      100.0 |    26.85 |         0/0 | 0.250 |
| GB      | Hybrid LP   |  731 |       686 |       74.7 |    18.69 |         0/0 | 0.250 |
| FR      | Prior       |  726 |       663 |       70.2 |    17.76 |         0/0 | 0.250 |
| FR      | Ridge       |  726 |       655 |       60.8 |    16.14 |         0/0 | 0.250 |
| FR      | HGB         |  726 |       642 |       57.8 |    14.72 |        13/0 | 0.246 |
| FR      | Simplex LS  |  726 |       677 |       85.8 |    24.56 |        10/0 | 0.247 |
| FR      | Fixed LS    |  726 |       671 |       82.2 |    26.81 |         4/0 | 0.249 |
| FR      | Persistence |  726 |       623 |       48.9 |    13.26 |      204/15 | 0.200 |
| FR      | Profile LP  |  726 |       726 |      100.0 |    24.56 |         0/0 | 0.250 |
| FR      | Hybrid LP   |  726 |       720 |       80.0 |    14.72 |         0/0 | 0.250 |
| GB-2026 | Prior       |  358 |       335 |       74.8 |    17.67 |         0/0 | 0.250 |
| GB-2026 | Ridge       |  358 |       315 |       63.8 |    16.91 |         0/0 | 0.250 |
| GB-2026 | HGB         |  358 |       308 |       64.9 |    18.07 |         0/0 | 0.250 |
| GB-2026 | Simplex LS  |  358 |       308 |       74.7 |    27.78 |       37/13 | 0.260 |
| GB-2026 | Fixed LS    |  358 |       305 |       74.2 |    28.41 |       40/13 | 0.258 |
| GB-2026 | Persistence |  358 |       320 |       56.4 |    13.87 |        55/5 | 0.226 |
| GB-2026 | Profile LP  |  358 |       358 |      100.0 |    27.78 |         0/0 | 0.250 |
| GB-2026 | Hybrid LP   |  358 |       341 |       75.8 |    18.07 |         0/0 | 0.250 |

Primary threshold .40, nominal 90%, cost wrong=1/defer=.25. Persistence uses previous class labels, others use only same aggregate observation. GB26 is additional temporal validation.

| Cohort       | $n$ | Above | Contained | Issued | Wrong |
|:-------------|----:|------:|----------:|-------:|------:|
| DC           |  52 |    50 |        52 |      0 |     0 |
| Chicago-old  |  51 |    35 |        50 |     27 |     0 |
| Boston-old   |  52 |    50 |        52 |     34 |     0 |
| NYC          |  52 |    52 |        52 |     25 |     0 |
| Philadelphia |  51 |    51 |        48 |     51 |     0 |
| Chicago-2025 |  51 |    13 |        51 |     22 |     0 |
| Boston-2025  |  51 |    20 |        51 |      0 |     0 |

All seven mobility cohorts, all-label mass box, 90%, $t=.75$. Earlier R05 two-class audit is preserved, not paired under identical information.

| Case    | Contract | Cov. |  $t$ | Contained | Issue | Wrong | Width (pp) |
|:--------|:---------|-----:|-----:|----------:|------:|------:|-----------:|
| Case    | Contract | Cov. |  $t$ | Contained | Issue | Wrong | Width (pp) |
| GB      | Target   |   90 | 0.30 |   729/731 |   368 |     0 |       33.9 |
| GB      | Target   |   90 | 0.40 |   729/731 |   308 |     0 |       33.9 |
| GB      | Target   |   90 | 0.50 |   729/731 |   304 |     0 |       33.9 |
| GB      | Target   |   95 | 0.30 |   731/731 |   327 |     0 |       38.5 |
| GB      | Target   |   95 | 0.40 |   731/731 |   263 |     0 |       38.5 |
| GB      | Target   |   95 | 0.50 |   731/731 |   252 |     0 |       38.5 |
| GB      | All      |   90 | 0.30 |   718/731 |   438 |     0 |       25.8 |
| GB      | All      |   90 | 0.40 |   718/731 |   415 |     0 |       25.8 |
| GB      | All      |   90 | 0.50 |   718/731 |   421 |     1 |       25.8 |
| GB      | All      |   95 | 0.30 |   723/731 |   394 |     0 |       30.0 |
| GB      | All      |   95 | 0.40 |   723/731 |   353 |     0 |       30.0 |
| GB      | All      |   95 | 0.50 |   723/731 |   358 |     0 |       30.0 |
| FR      | Target   |   90 | 0.30 |   726/726 |   245 |     0 |       49.3 |
| FR      | Target   |   90 | 0.40 |   726/726 |   118 |     0 |       49.3 |
| FR      | Target   |   90 | 0.50 |   726/726 |   110 |     0 |       49.3 |
| FR      | Target   |   95 | 0.30 |   726/726 |   213 |     0 |       54.5 |
| FR      | Target   |   95 | 0.40 |   726/726 |    84 |     0 |       54.5 |
| FR      | Target   |   95 | 0.50 |   726/726 |    59 |     0 |       54.5 |
| FR      | All      |   90 | 0.30 |   719/726 |   395 |     0 |       26.9 |
| FR      | All      |   90 | 0.40 |   719/726 |   366 |     0 |       26.9 |
| FR      | All      |   90 | 0.50 |   719/726 |   380 |     0 |       26.9 |
| FR      | All      |   95 | 0.30 |   722/726 |   359 |     0 |       30.3 |
| FR      | All      |   95 | 0.40 |   722/726 |   327 |     0 |       30.3 |
| FR      | All      |   95 | 0.50 |   722/726 |   335 |     0 |       30.3 |
| GB-2026 | Target   |   90 | 0.30 |   356/358 |   175 |     0 |       34.0 |
| GB-2026 | Target   |   90 | 0.40 |   356/358 |   148 |     0 |       34.0 |
| GB-2026 | Target   |   90 | 0.50 |   356/358 |   135 |     0 |       34.0 |
| GB-2026 | Target   |   95 | 0.30 |   358/358 |   156 |     0 |       38.6 |
| GB-2026 | Target   |   95 | 0.40 |   358/358 |   121 |     0 |       38.6 |
| GB-2026 | Target   |   95 | 0.50 |   358/358 |   107 |     0 |       38.6 |
| GB-2026 | All      |   90 | 0.30 |   352/358 |   210 |     0 |       25.9 |
| GB-2026 | All      |   90 | 0.40 |   352/358 |   188 |     0 |       25.9 |
| GB-2026 | All      |   90 | 0.50 |   352/358 |   191 |     0 |       25.9 |
| GB-2026 | All      |   95 | 0.30 |   354/358 |   182 |     0 |       30.3 |
| GB-2026 | All      |   95 | 0.40 |   354/358 |   158 |     0 |       30.3 |
| GB-2026 | All      |   95 | 0.50 |   354/358 |   162 |     0 |       30.3 |

All 90/95% mass-box results, both label contracts, all thresholds. Full machine-readable comparisons include every method and seven mobility cohorts; repeated rows do not represent independent samples.

# Decision risk, cost and matched comparison

Issue is classified above/below only if the entire interval is uniformly on that side, with $10^{-7}$ conservative numerical guard. Count $I$ issued, $E$ wrong, $N$ held out; report conditional error $E/I$ only when $I>0$. Average utility loss $C_d=[E+d(N-I)]/N$ uses dimensionless user-assumed wrong cost 1 and defer cost $d$. At the same native issue budget, compare only methods with enough issued periods ordered by their threshold margin (then date). Fixed 10/25/50% budgets use floor of test count. Unavailable budgets remain unavailable. All-label GB mass box at 415 issues has no errors; ridge/HGB have one, CQR zero at that budget, not proof of universal dominance. FR 366 and 2026 GB 188 matched cases give zero for all competing methods at those budgets. The native ridge usually issues more, with lower cost at .10/.25/.50. Break-even defer cost against ridge for the box’s native issuance is .0321 GB, .0112 FR and .0519 GB26. These are algebraic crossings of observed loss curves, not measured financial losses.

Descriptive circular block resampling uses 2,000 draws, 28 consecutive eligible daily indices or 4 weekly indices, and seed 20261225; gaps in eligible dates and temporal dependence limit interpretation. Full paired cost/MAE/issue intervals are in CSV. In GB all-label box minus CQR .25 cost is .0174 \[.0126,.0226\], FR .0372 \[.0289,.0458\], GB26 .0154 \[.0056,.0258\]. A positive cost difference favors CQR under that cost. At .50 share threshold, British 2024–25 mass box 421 issues includes one wrong, so zero-error results are not universal. In transport recent Boston still has no mass-box issuance, and the DC/historical cohorts may have few below-threshold cases.

# Reproducibility instructions and integrity

Use Python 3 with pinned dependencies and Node.js. From R06 folder (raw NESO CSV obtained from separate original R05 gzip if redoing raw intake; original RTE CSV from R06 data archive):

    python code/ingest_r06.py /path/to/neso_generation.csv
    python code/ingest_2026.py /path/to/neso_generation.csv
    python code/test_certificate.py
    python code/run_r06.py --group energy
    python code/run_r06.py --group mobility
    python code/run_labelled.py
    python code/run_temporal.py
    python code/summarize_r06.py
    python code/summarize_labelled.py
    python code/render_r06.py
    python code/build_app.py
    node code/test_app_r06.js
    python code/test_app_browser.py

Raw intake is optional when using verified hourly and mobility aggregates. For reproducible CPU usage use OPENBLAS_NUM_THREADS=1 and OMP_NUM_THREADS=1. The browser test requires Playwright and Chromium. The full 87,000 interval rows contain date, actual share, point prediction, interval, feasibility, and joint event (where applicable). Replayed app data round interval values to twelve decimals, and exact decision counts with numerical margin are verified versus Python summaries; 1,200 summary settings and 9,600 field matches. Browser application is a historical interval interpreter with recomputed thresholds and relative costs, not a live LP engine or operator API. R05 old app remains available under r05.html. R06 source, protocol, QA, manuscript/appendix, results, provider terms and data hashes are delivered as versioned artifacts. The research paper contains the AI disclosure.

# Operational balancing and regret audit

## Scope, source semantics and completeness

The operational work uses two public British data publishers, not two independent electricity grids. NESO paired cost and volume sources: [daily balancing costs](https://www.neso.energy/data-portal/daily-balancing-costs-balancing-services-use-system) and [daily balancing volumes](https://www.neso.energy/data-portal/daily-balancing-volume-balancing-services-use-system). Source files and metadata for FY2020–21 through FY2026–27, original hashes, missing-period workbook, and exact receipts are archived in `operational/`. The most recent year is partial. Map settlement period using Europe/London local midnight + elapsed 30 minute increments (46/50 periods at DST); no assumption that settlement date equals UTC date. 117,565 unique matched time keys; no zero-filled missing days. Source documentation for cost units differs: FY2022–23 explicitly labels the component GBP million while FY2025–26 explicitly labels it GBP. Do not infer a conversion from raw magnitude. The within-day cost share is invariant to common multiplicative units; no cross-year absolute cost sums, and mixed fiscal-source days removed only for cost query. Use absolute cost magnitudes assigned by the sign of the reported imbalance volume; sign of cost itself is not the direction. Negative signed expenses are not clipped to zero.

Elexon system prices by settlement day: <https://bmrs.elexon.co.uk/system-prices>; documentation [system-price endpoint documentation](https://bmrs.elexon.co.uk/api-documentation/endpoint/balancing/settlement/system-prices/%7BsettlementDate%7D). Market index endpoint `/datasets/MID/stream`; preserve each gzip-compressed raw response’s original bytes. For MID, exact duplicate (UTC time, provider, price, volume) records are deduplicated, conflicting provider keys excluded, valid positive reported traded volume used for the weighted descriptive index. Elexon net imbalance and accepted volume are different quantities. Source latest-run price is a settlement estimate/calculation, not a verified executed forward-market price or final participant invoice. The full acquisition supplied 848 requests (821 daily price, 27 monthly MID) with no failures. A UK settlement day at the end of March 2026 ends at 23:00 UTC, so March 31 UTC lacks its final two slots and is omitted. The prior January pilot also retained 4,217 BOALF acceptance-segment records in the requested inclusive interval, 4,992 bid-volume and 4,992 offer-volume records (including zero rows), and a priced stack example of 25 bids and four offers in one settlement period. These are not independent model decisions. The full Elexon dataset supports an actual accepted-volume outcome; the pilot is used as a provenance check, not appended twice.


| Elexon intake field             |    Count |
|:--------------------------------|---------:|
| Daily settlement-price slots    |   39,406 |
| Raw MID records                 |   78,636 |
| Price slots with eligible MID   |   39,395 |
| Conflicting provider timestamps |        0 |
| Invalid offer/bid sign slots    |        0 |
| NESO–Elexon matched times       |   39,392 |
| Sign agreement                  |  94.156% |
| Pearson correlation             | 0.915442 |


The January 2024 pilot contains 1,488 matched times and 97.917% sign agreement; the expanded archive is less concordant. No forced sign alignment, no claim of identical datasets. Source snapshot verifies 848 price/index responses and 57 initial-file digests; all 39 R06 result files and 18 input files retained byte-identically.


| Source | Target      | Fit | Cal. | Test | 2026 |
|:-------|:------------|----:|-----:|-----:|-----:|
| NESO   | volume      | 726 |  364 |  725 |  339 |
| NESO   | cost        | 724 |  362 |  723 |  338 |
| NESO   | volume-2h   | 726 |  364 |  725 |  339 |
| NESO   | cost-2h     | 711 |  346 |  725 |  339 |
| Elexon | volume      | 366 |  181 |  184 |   89 |
| Elexon | accepted    | 366 |  181 |  184 |   89 |
| Elexon | exposure    | 365 |  178 |  184 |   89 |
| Elexon | volume-2h   | 366 |  181 |  184 |   89 |
| Elexon | accepted-2h | 366 |  181 |  184 |   89 |
| Elexon | exposure-2h | 361 |  176 |  182 |   89 |


Each fit uses its own historic outcome. Test columns: NESO 2024–25, Elexon 2025 H2. Elexon 2026 Q1 is descriptive ($n=89$). Exclusions are recorded by date, target and reason. No missing future variable is imputed.

## Chronological protocol and information contracts

`PROTOCOL_R07.md` precedes the long-horizon response analysis. Predict afternoon (12:00–24:00 UTC) positive and negative masses from 00:00–10:00 UTC generation alone or with observed earlier imbalance volumes and other actions; two hours omitted before the target. After the documented long-horizon failure, `NEAR_HORIZON_PROTOCOL.md` specifies a distinct exploratory two-hour target from noon to 14:00 UTC, cutoff 11:00 UTC, adding the most recent four observed half-hour records and last observed generation hour. These are retrospective snapshots and no timestamp-vintage archive or independently verified pre-decision publication timing is available. This prevents claiming live forecast validity. The cost mass normalization is the same-day prefix magnitude, never actual future total. For generation-only the hidden denominator defines a response scale and need not be known to predict its normalized ratio. Direct predictors observe identical features within each contract; the operational-only comparator uses actual prefix directional shares, not a label in the forecast window. A second protocol freezes this added comparison before its outputs. No earlier R06 numerical results are regenerated.

Class regressions predict log(1+normalized mass) with HGB (depth 3, 200 iterations, learning rate .05, L2=1, seed 20261226, no early stopping), exponentiate, subtract one and clamp nonnegative. Fit-only RMS scales of class and total residuals relative to positive predicted total (floor $10^{-6}$ for the denominator, scales floor .01); joint score maximum as in Section 4. Projection uses a positive $10^{-9}$ total lower floor solely to prevent division by zero in the normalized support; infeasibility is separately counted, not silently repaired. Ridge (standardized predictors, penalty 1), share HGB and fit prior use split absolute residuals; quantile HGB uses fitted .05/.95 quantiles reordered before CQR. The mass-point comparator calibrates its scalar residual, while the mass-box uses joint class/total score. The exact split rank is $\lceil(n_c+1)(1-\alpha)\rceil$. Fixed prefix comparator uses final four halfhours’ share; fallback complete prefix or fit mean if zero. No post-target feature or holdout tuning is used. Elexon Q1 2026 has 89 complete days, below the originally declared 90-day test adequacy minimum. It is retained as descriptive temporal evidence only. 2024–25 dates are already used in the preceding generation audit but the operational outcomes are different; the shorter window is explicitly exploratory rather than a fresh confirmatory holdout. New 2026 evaluation is temporal, not prospective.

## Derivation, interpretability and numerical audit

With finite action menu and affine losses, regret is a pointwise maximum of affine pairwise loss contrasts. The exact worst-case value over the share support is the maximum of the individual linear-support values (Theorem 4). Because the support is compact and every contrast attains its maximum, the deterministic minimax choice is attained; uniform optimality is equivalent to zero worst-case regret. Positive direction loss $1-p$, negative $p$ and deferral $d$ are defined normalized exposures, not binary wrong/defer loss from R06. The observed loss is an unaddressed-direction mass share or cost/exposure share: for a positive label, the negative mass is counted, and vice versa. The deferral penalty is a scenario parameter, not a measured operator fee. Arithmetic regret is relative to the minimum of the three losses at realized $p$. A wrong directional issue compares with the realized majority ($p>.5$ or $p<.5$); exact ties cannot be a strict wrong direction. The optimal robust action need not certify a majority. We compare minimax regret, minimax loss, strict majority gate with a $10^{-7}$ numerical guard, and the point policy (no support guarantee). Under tie, choose defer then negative then positive. The post-primary intersection diagnostic combines separately calibrated nominal 95% mass and direct HGB share intervals. If $E_m$ and $E_h$ are the two containment events, $\Pr(E_m\cap E_h)\ge1-\Pr(E_m^c)-\Pr(E_h^c)\ge.90$ under the two marginal exchangeability assumptions, not independence. The exact intersection remains a share interval (or empty, then defer). It is reported only at nominal 90%, not 95%. No additional model fit or selection on intersection results was performed. The additional Elexon exposure-weighted loss is $\sum_d T_d f_{a_d}(p_d)/\sum_d T_d$ where $T_d$ is the realized aggregate price-spread exposure; this is a defined empirical ratio, not participant savings/invoice. No absolute NESO averaging across fiscal units. An empty/nonfinite support defers; coverage counts it as failure.

#### Nominal 90%, Operations contract, minimax regret, $d=0.25$.

| Source/target      | Test    | $n$ | Box cov. | Box $I/E$ | Box loss | Ridge $I/E$ | Ridge loss | Prefix loss |
|:-------------------|:--------|----:|---------:|----------:|---------:|------------:|-----------:|------------:|
| Source/target      | Test    | $n$ | Box cov. | Box $I/E$ | Box loss | Ridge $I/E$ | Ridge loss | Prefix loss |
| NESO volume        | 2024-25 | 725 |      725 |       0/0 |   0.2500 |         0/0 |     0.2500 |      0.2500 |
| NESO volume        | 2026    | 339 |      339 |       0/0 |   0.2500 |         0/0 |     0.2500 |      0.2500 |
| NESO volume-2h     | 2024-25 | 725 |      725 |       0/0 |   0.2500 |         0/0 |     0.2500 |      0.2500 |
| NESO volume-2h     | 2026    | 339 |      339 |       0/0 |   0.2500 |         0/0 |     0.2500 |      0.2500 |
| NESO cost          | 2024-25 | 723 |      723 |       0/0 |   0.2500 |         0/0 |     0.2500 |      0.2500 |
| NESO cost          | 2026    | 338 |      338 |       0/0 |   0.2500 |         0/0 |     0.2500 |      0.2500 |
| NESO cost-2h       | 2024-25 | 725 |      725 |       0/0 |   0.2500 |         0/0 |     0.2500 |      0.2500 |
| NESO cost-2h       | 2026    | 339 |      339 |       0/0 |   0.2500 |         0/0 |     0.2500 |      0.2500 |
| Elexon volume      | 2025-H2 | 184 |      184 |       0/0 |   0.2500 |         0/0 |     0.2500 |      0.2500 |
| Elexon volume      | 2026-Q1 |  89 |       89 |       0/0 |   0.2500 |         0/0 |     0.2500 |      0.2500 |
| Elexon volume-2h   | 2025-H2 | 184 |      184 |       0/0 |   0.2500 |         0/0 |     0.2500 |      0.2500 |
| Elexon volume-2h   | 2026-Q1 |  89 |       89 |       0/0 |   0.2500 |         0/0 |     0.2500 |      0.2500 |
| Elexon accepted    | 2025-H2 | 184 |      184 |       0/0 |   0.2500 |         1/0 |     0.2497 |      0.2793 |
| Elexon accepted    | 2026-Q1 |  89 |       89 |       0/0 |   0.2500 |         0/0 |     0.2500 |      0.2566 |
| Elexon accepted-2h | 2025-H2 | 184 |      182 |       2/2 |   0.2540 |        12/2 |     0.2562 |      0.2512 |
| Elexon accepted-2h | 2026-Q1 |  89 |       88 |       0/0 |   0.2500 |         2/0 |     0.2491 |      0.2572 |
| Elexon exposure    | 2025-H2 | 184 |      184 |       0/0 |   0.2500 |         0/0 |     0.2500 |      0.2500 |
| Elexon exposure    | 2026-Q1 |  89 |       89 |       0/0 |   0.2500 |         0/0 |     0.2500 |      0.2500 |
| Elexon exposure-2h | 2025-H2 | 182 |      182 |       0/0 |   0.2500 |         0/0 |     0.2500 |      0.2500 |
| Elexon exposure-2h | 2026-Q1 |  89 |       89 |       0/0 |   0.2500 |         0/0 |     0.2500 |      0.2500 |

#### Nominal 90%, Operations contract, minimax regret, $d=0.50$.

| Source/target      | Test    | $n$ | Box cov. | Box $I/E$ | Box loss | Ridge $I/E$ | Ridge loss | Prefix loss |
|:-------------------|:--------|----:|---------:|----------:|---------:|------------:|-----------:|------------:|
| Source/target      | Test    | $n$ | Box cov. | Box $I/E$ | Box loss | Ridge $I/E$ | Ridge loss | Prefix loss |
| NESO volume        | 2024-25 | 725 |      725 |       0/0 |   0.5000 |      105/33 |     0.4831 |      0.5000 |
| NESO volume        | 2026    | 339 |      339 |       0/0 |   0.5000 |       57/14 |     0.4772 |      0.5000 |
| NESO volume-2h     | 2024-25 | 725 |      725 |       0/0 |   0.5000 |       71/13 |     0.4715 |      0.5000 |
| NESO volume-2h     | 2026    | 339 |      339 |       0/0 |   0.5000 |        40/7 |     0.4646 |      0.5000 |
| NESO cost          | 2024-25 | 723 |      723 |       0/0 |   0.5000 |      160/50 |     0.4745 |      0.5000 |
| NESO cost          | 2026    | 338 |      338 |       0/0 |   0.5000 |       72/26 |     0.4786 |      0.5000 |
| NESO cost-2h       | 2024-25 | 725 |      725 |       0/0 |   0.5000 |      117/28 |     0.4607 |      0.5000 |
| NESO cost-2h       | 2026    | 339 |      339 |       0/0 |   0.5000 |       82/23 |     0.4482 |      0.5000 |
| Elexon volume      | 2025-H2 | 184 |      184 |       0/0 |   0.5000 |        13/4 |     0.4927 |      0.5000 |
| Elexon volume      | 2026-Q1 |  89 |       89 |       0/0 |   0.5000 |         6/2 |     0.4894 |      0.5000 |
| Elexon volume-2h   | 2025-H2 | 184 |      184 |       0/0 |   0.5000 |        28/8 |     0.4669 |      0.5000 |
| Elexon volume-2h   | 2026-Q1 |  89 |       89 |       0/0 |   0.5000 |        14/4 |     0.4637 |      0.5000 |
| Elexon accepted    | 2025-H2 | 184 |      184 |       3/2 |   0.4985 |       58/12 |     0.4812 |      0.4845 |
| Elexon accepted    | 2026-Q1 |  89 |       89 |       1/0 |   0.4974 |        13/1 |     0.4872 |      0.4857 |
| Elexon accepted-2h | 2025-H2 | 184 |      182 |      25/4 |   0.4777 |       58/12 |     0.4614 |      0.4514 |
| Elexon accepted-2h | 2026-Q1 |  89 |       88 |       1/1 |   0.5013 |        29/5 |     0.4653 |      0.4687 |
| Elexon exposure    | 2025-H2 | 184 |      184 |       0/0 |   0.5000 |        11/2 |     0.4896 |      0.5000 |
| Elexon exposure    | 2026-Q1 |  89 |       89 |       0/0 |   0.5000 |         3/0 |     0.4888 |      0.5000 |
| Elexon exposure-2h | 2025-H2 | 182 |      182 |       0/0 |   0.5000 |       22/10 |     0.4933 |      0.5000 |
| Elexon exposure-2h | 2026-Q1 |  89 |       89 |       0/0 |   0.5000 |         9/3 |     0.4831 |      0.5000 |

#### Elexon exposure-weighted sensitivity.

The following ratios weight measured price-spread exposure mass, not actual net cost. The same held-out dates are repeated across methods.


| Outcome     | Test    | $n$ |    Box |  Ridge |    HGB |
|:------------|:--------|----:|-------:|-------:|-------:|
| exposure    | 2025-H2 | 184 | 0.5000 | 0.4894 | 0.4934 |
| exposure    | 2026-Q1 |  89 | 0.5000 | 0.4916 | 0.4981 |
| exposure-2h | 2025-H2 | 182 | 0.5000 | 0.5104 | 0.4803 |
| exposure-2h | 2026-Q1 |  89 | 0.5000 | 0.5246 | 0.4885 |


At $d=.25$, both accepted-direction mass-box issues in the H2 2025 shorter horizon fall outside their calibrated intervals. Both fail the joint score. Correctness conditional on support therefore does not imply population-level risk. The exploratory intersection is only nominal 90%, with six issues/two wrong and loss .2542 on these 184 dates. It does not beat the prefix baseline (.2512). Paired mass-box minus prefix loss at $d=.25$ is .0028, the descriptive circular block interval \[–.0082,.0169\]. All 260 paired contrasts and 6,720 summary settings are in CSV; no selection-adjusted inference.

Independent QA: 6,000 direct regret and 6,000 worst-loss evaluations, 6,800 decision comparisons; 600 synthetic and 1,600 real LP endpoint checks, maximum discrepancy $8.9\times10^{-16}$. 21,989 joint-event share checks and 472,968 realized regret bounds on contained states pass. App math: 6,864 calculator comparisons, 2 invalid-input checks; 6,720 unique aggregate settings. All 20 target/source/horizon/test cases.

## Reproduction and boundary

From the R07 root (Python 3.12; pinned scientific stack; Node.js for app):

    # Raw archived operational sources included. Optional download:
    python operational/download_elexon.py
    # Only new experiments:
    python code/operational_r07.py NESO
    python code/operational_r07.py Elexon
    python code/operational_r07.py NESO near
    python code/operational_r07.py Elexon near
    python code/prefix_operational_r07.py NESO
    python code/prefix_operational_r07.py Elexon
    python code/intersect_operational_r07.py
    python code/verify_operational_r07.py
    python code/summarize_operational_r07.py
    python code/build_operational_app.py
    node code/test_operational_app.js

Use one BLAS/OpenMP thread for the model runs. The original R06 aggregate and per-case outputs and code remain, no need to rerun their experiments. New output files per source and horizon retain all loss levels, rules, method/contract labels, intervals, exposures and decision records; repeated rows are not independent data. Paired circular 28-day eligible-index resampling (2,000 draws) is descriptive and does not resolve time dependence, overlap, missing days, method selection or multiplicity. The app serves aggregate result tables and evaluates the exact closed-form certificate interactively; not a live operator or market feed. Source raw records remain in the private reproducibility archive; public code and aggregated summaries permit verification via the official sources. No operational causal saving claim and no permission or invoice from a balancing participant. No new geographical validation of actual balancing beyond Great Britain.
