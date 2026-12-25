# R06 — Multi-class conditional mass certificates
The public repository now includes R06 source, fixed and exploratory protocols, derived study-level aggregates, full interval records and the two independent official data sources' provenance. The R05 application remains in docs/r05.html; original R05 code/data unchanged.
- NESO (GB), supported by National Energy SO Open Data, NESO Open Data Licence.
- RTE/ODRÉ éCO2mix (France), Licence Ouverte v2.0 Etalab; see metadata and exact source API query.
- Mobility aggregate provenance: retained R05 sources. No raw ride IDs.
## Reproduce
In this version subdirectory decompress all .csv.gz in data_r06 and results before executing (e.g. gzip -dk). Install Python numpy/pandas/scipy/scikit-learn/matplotlib and Node. Run test_certificate.py, run_r06.py --group energy, --group mobility, run_labelled.py, run_temporal.py, summarize_r06.py, summarize_labelled.py. Raw re-intake is optional; official original NESO/RTE snapshots separately archived in the project Drive; original RTE exact API URL is included. The app builds from code/build_app.py; copy the generated r06_data to docs/r06_data. For a local app replay, copy the published docs/index.html and docs/r06_metrics.js to r06/docs before running app parity and browser tests.
Threshold and cost results are historical, not operational. LP conditional feasibility is not evidence of forecasting skill. See protocols, summaries and QA.
