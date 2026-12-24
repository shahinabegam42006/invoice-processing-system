# Validation report

Run: 24 December 2026, Python 3.12.3, Linux. Not yet run on Windows.

| ID | Case | Expected | Observed | Status |
|---|---|---|---|---|
| T01 | Normal practice file | 160 valid, 0 invalid, input unchanged | As expected, exit 0 | PASS |
| T02 | Empty file and missing file (synthetic) | Exit 1, clear error, no outputs | As expected for both | PASS |
| T03 | Synthetic record dated `13-01-2026` | Rejected for non-ISO date | As expected, 0 valid and 1 invalid | PASS |

Full rows: `tests/validation-results.csv`. Console evidence: `evidence/T01.txt` to `T03.txt`.
Five additional unit tests passed (`evidence/unit-tests.txt`).

The official validation-template.csv was not available, so the results file uses its own columns.
Copy these results into the official template once you have it.
