# Task 4 validation report

Environment: Linux, Python 3.12.3. All inputs are synthetic. Not run on Windows.

| ID | Type | Case | Expected | Actual | Status | Evidence |
|---|---|---|---|---|---|---|
| T01 | Integration | Normal input | exit 0; grand total 284412.56 | exit codes 0, 0, 0; total 284412.56 | PASS | `evidence/task4/cli-output.txt` |
| T02 | Integration | Missing or empty input | both exit 1; no output files | exit codes 1, 1; output folder absent | PASS | `evidence/task4/cli-output.txt` |
| T03 | Integration | Constraint violation (duplicate invoice_id) | 1 invalid record; total 27.00 | exit 0; expected values found | PASS | `evidence/task4/cli-output.txt` |
| T04 | Packaging | Clean install and imports | install, imports and pip check all exit 0 | exit codes 0, 0, 0 | PASS | `evidence/task4/install.txt` |
| T05 | Integration | Installed API server | summary returns grand total 284412.56 | total returned | PASS | `evidence/task4/api-serve.txt` |

## Automated tests
27 passed, 0 failed (`evidence/task4/test-results.txt`).

| Type | Tests |
|---|---|
| Unit | Task 1 parser (5), Task 2 calculations and validation (7) |
| Integration | Task 3 API (6), Task 4 CLI, empty and duplicate records (9) |
| Packaging | T04 clean install, imports and pip check (run by the validation runner) |

## Observations
- The existing parser already handled empty and duplicate records; Task 4 adds tests, no logic changes.
- The test suite imports from `src/`. The installed `invoice-tool` command is checked by T01-T05.
- `serve` in the unit tests mocks Uvicorn; T05 starts the real installed server.
- Evidence is captured text output, not screenshots.
