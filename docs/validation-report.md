# Validation Report

## Task 1 – Invoice CSV Parsing

Run: 24 December 2026, Python 3.12.3, Linux.

| ID | Case | Expected | Observed | Status |
|---|---|---|---|---|
| T01 | Normal practice file | 160 valid, 0 invalid, input unchanged | As expected, exit 0 | PASS |
| T02 | Empty file and missing file (synthetic) | Exit 1, clear error, no outputs | As expected for both | PASS |
| T03 | Synthetic record dated `13-01-2026` | Rejected for non-ISO date | As expected, 0 valid and 1 invalid | PASS |

Full rows: `tests/validation-results.csv`. Console evidence: `evidence/T01.txt` to `T03.txt`. Five additional unit tests passed (`evidence/unit-tests.txt`).

## Task 2 – Automate Validation

Run: 25 December 2026, Python 3.12.3, Windows.

| ID | Case | Expected | Observed | Status |
|---|---|---|---|---|
| T01 | Normal practice file | 160 valid, 0 invalid, grand total 284412.56, input unchanged | As expected, exit 0 | PASS |
| T02 | Empty file and missing file | Exit 1, clear error, no outputs, no crash | As expected for both | PASS |
| T03 | Synthetic zero, negative, multiple-error and duplicate rows | 1 valid, 4 invalid with reasons, total 22.01 | As expected, exit 0 | PASS |

Full rows: `tests/task2-validation-results.csv`. Evidence: `evidence/task2/`. Unit tests: 12 passed. Task 1 regression: see `evidence/task2/regression.txt`.

## Task 3 - Reporting API

26 December 2026, Python 3.15.2, Windows, against a local Uvicorn server. T01, T02 and T03 passed.

| ID | Case | Expected | Observed | Status |
|---|---|---|---|---|
| T01 | Normal requests | HTTP 200; 5 customers match Task 2 output; total 284412.56; input unchanged | As expected | PASS |
| T02 | Empty and missing data file | HTTP 503; server stays up | As expected for both | PASS |
| T03 | Unknown customer, query parameter, synthetic zero quantity | 404; 400; 1 invalid, total 22.00 | As expected | PASS |

Full rows: `tests/task3-validation-results.csv`. Evidence: `evidence/task3/`. Unit tests: 18 passed.
Tasks 1 and 2 regression (run on a temporary copy): `evidence/task3/regression.txt`.
