# FFLS Information Sufficiency Frontier — v1.0.0

Reusable research software accompanying *When Is Information Sufficient? Sharp Fuzzy Decision Certificates under Partial Observations* (R09). This is a general fixed-support partial-prefix class-share projection, not an energy-specific forecasting model. The six examples are entirely synthetic and explicitly separate from the 2,175 historical periods. No private records or new large experiments are included.

## Install and run (Python 3.10+, no runtime dependencies)

From the repository root:
```sh
python -m pip install ./toolkit
python -m ffls_frontier toolkit/examples/cases.json
```
Or without installing:
```sh
PYTHONPATH=toolkit/src python -m ffls_frontier toolkit/examples/cases.json
PYTHONPATH=toolkit/src python -m unittest discover -s toolkit/tests -v
```
The optional independent LP oracle needs NumPy and SciPy. The other tests do not. The minimal test scope is six synthetic fixtures, every query subset (48 cases), 90 feasible endpoint checks and three infeasible cases, 20 trace stages checked against the browser JavaScript implementation. See [verification](verification.txt).

## API

```python
from ffls_frontier import certificate
r = certificate(
    lower=[2,2,1], upper=[9,9,3],
    total=[11,14], prefix_total=8,
    observed={0:6}, target=0, threshold=0.4
)
print(r.as_dict())
# lower ≈ 0.428571, upper = 0.75, decision = "above"
```

Use identical nonnegative mass/count units for all bounds and prefix values. Class indices start at zero. A total interval must have a strictly positive lower bound. A certificate is relative to feasible unknown full class masses and exact observed partial class masses; unmeasured prefixes have only their known total, not future labels. A result is above, below, defer (touching or straddling the threshold), or infeasible. Infeasible supports are never treated as certainties. The implementation normalizes units and uses finite floating-point arithmetic and a 1e-7 decision margin. Invalid schema raises ValueError. Extreme floating-point scales and uncertain observations are outside the stated numerical contract.

The JSON fixture structure supports a complete **illustrative** prefix allocation and a declared query path for retrospective replay. During each stage only selected classes are revealed. For prospective use call certificate() with the observations actually available; do not input unavailable future measurements. A first certificate along the given path is not a globally optimal sequence. Statistical calibration, temporal drift, loss-based policies and action-conditional coverage are separate questions; this tool does not promise statistical safety or correctness when the support itself misses reality.

## Synthetic scenarios

| Domain | Example purpose |
|---|---|
| Manufacturing | Target component share crosses the threshold after one observation |
| Water management | Reclaimed-water share falls below threshold after observation of another class |
| Logistics | Delivery-zone share certified after one observation |
| Telecommunications | Additional observations narrow support without settling the direction |
| Materials recovery | Certificate without extra measurements |
| Inventory | Inconsistent measurement yields an empty support, never a directional certificate |

These are demonstrations of generality of the mathematical interface, not evidence of operational performance in these sectors.

## Cite and reproduce

Use the repository [CITATION.cff](../CITATION.cff) with the version-specific reference release. Code is CC0-1.0 (original project code); the new synthetic examples are also released as CC0. Historical third-party data/derived results retain the attribution and terms in the repository; private inputs are not redistributed. Historical aggregate dashboard and its reproduction instructions are at [R09](../R09/README.md). The complete historical experiment requires separately authorized data access; the public toolkit, its fixtures, all tests and browser calculator run without those inputs.

Live calculator: https://shaikhamalkawi-ux.github.io/ffls-mobility-decision-audit/toolkit.html
