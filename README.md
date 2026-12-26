# Invoice Processing System

## Overview
A small Python tool that reads invoice CSV files, converts fields to explicit types, reports bad rows,
calculates totals for the valid invoices and serves customer summaries through a local API.

## Internship context
Swynex Python Developer Internship. This is a simulated practice case.

- Task 1, **Parse Invoice CSV**: completed
- Task 2, **Automate Validation**: implemented
- Task 3, **Expose Reporting API**: implemented
- Task 4, **Package and Test Tool**: implemented

## Task 1 objectives
- Read the CSV with explicit types
- Log malformed and invalid rows without changing the source
- Record three validation cases with evidence

## Task 2 objectives
- Validate positive quantities (and the other documented rules)
- Compute invoice totals with decimal arithmetic
- Record three validation cases with evidence

## Technologies
Python (tested on 3.12.3). Tasks 1 and 2 use the standard library only: csv, decimal, datetime, logging,
pathlib, unittest. Task 3 adds FastAPI, Uvicorn and HTTPX (for tests).
Task 4 adds packaging with `pyproject.toml` and setuptools.

## Structure
```
pyproject.toml  package settings (Task 4)
src/invoice_cli.py, tests/test_task4_cli.py, tests/run_task4_validation.py (Task 4)
evidence/task4/ Task 4 evidence
data/      practice-data.csv, data-dictionary.csv, mock-input.json
src/       invoice_parser.py, invoice_validator.py, reporting_api.py (Task 3)
tests/     test_invoice_parser.py, test_invoice_validation.py,
           run_validation.py (Task 1), run_task2_validation.py,
           validation-results.csv (Task 1), task2-validation-results.csv, fixtures/
output/    parsed-invoices.csv, invalid-records.csv (Task 1)
           valid-invoices.csv, validation-invalid-records.csv, validation-summary.csv (Task 2)
logs/      parser.log, validation.log
docs/      requirement-analysis.md, assumptions.md, validation-report.md
evidence/  Task 1 evidence; task2/ for Task 2; task3/ for Task 3
```

## Input data
**Synthetic** practice data: 160 records with `invoice_id, date, customer_code, quantity, unit_price, tax_rate`.
`mock-input.json` holds the same records. The scripts read CSV only; a Task 2 unit test checks that
the mock records give the same totals.

## Task 1 features
Explicit types, all problems per row reported together, duplicate detection, empty/missing/bad-header
handling, separate output files, log file, source file never written to.

## Task 2 features
Reuses the Task 1 parser, so both apply the same rules. Adds `line_subtotal`, `tax_amount` and
`invoice_total` to valid rows. Invalid rows are excluded from all totals.

```
line_subtotal = round(quantity x unit_price)
tax_amount    = round(line_subtotal x tax_rate / 100)
invoice_total = line_subtotal + tax_amount
```
`round` means 2 decimal places, half-up. The formula and rounding are project assumptions.

## Installation
Install Python 3.10 or newer, then download or clone the repository. The Task 1 and 2 scripts need no
packages; the API and the full test suite need `python -m pip install -r requirements.txt`.

## Run (from the project folder)
Windows (use `python3` on Linux/macOS):
```
python src/invoice_parser.py
python src/invoice_parser.py --input path\to\file.csv --output-dir output --log logs\parser.log
python tests/run_validation.py
python src/invoice_validator.py
python src/invoice_validator.py --input path\to\file.csv --output-dir my-output --log my-output\validation.log
python tests/run_task2_validation.py
python -m unittest discover -s tests -v
```
Exit code 0 means the file was processed (rows may still be rejected); 1 means a file-level error.
`tests/run_validation.py` and `tests/run_task2_validation.py` rewrite their own results and evidence files.
A run with a custom `--input` overwrites the default outputs unless you change `--output-dir` and `--log`.

## Outputs
- `output/parsed-invoices.csv`: valid rows with original field names and values
- `output/invalid-records.csv`: line number, reasons and original values (header only if none)
- `logs/parser.log`: rejected rows and summary counts for the latest run
- `output/valid-invoices.csv`: valid rows plus the three calculated columns
- `output/validation-invalid-records.csv`: line number, reasons and original values
- `output/validation-summary.csv`: record counts and sums over valid rows
- `logs/validation.log`: rejected rows and summary for the latest Task 2 run

## Validation results
Task 1: T01, T02, T03 PASS. Task 2: T01, T02, T03 PASS. 12 unit tests pass (5 Task 1, 7 Task 2).
Practice data: 160 valid, 0 invalid; subtotal 258819.00, tax 25593.56, grand total 284412.56
(no currency is given). See `docs/validation-report.md`.

## Task 3: Reporting API
**Objective:** expose a summary by customer and return errors for invalid requests.

The API reads `data/practice-data.csv` (synthetic) on every request, using the Task 1 parser and the
Task 2 calculations. It does not write or change any invoice data.

### Setup and start (Windows Command Prompt, from the project folder)
```
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m uvicorn reporting_api:app --app-dir src
```
In PowerShell activate with `.venv\Scripts\Activate.ps1`. On Linux/macOS use `python3` and
`source .venv/bin/activate`. Base URL: `http://127.0.0.1:8000`. Stop with Ctrl+C.

Interactive documentation: `http://127.0.0.1:8000/docs` (the page loads its scripts from a public CDN,
so it needs internet; the API itself does not).

### Endpoints (all GET, no query parameters on `/api/v1`)
| URL | Purpose | Success | Errors |
|---|---|---|---|
| `/health` | Server is running | 200 | - |
| `/api/v1/summary` | Overall counts and totals | 200 | 400, 503 |
| `/api/v1/customers` | Summary for every customer | 200 | 400, 503 |
| `/api/v1/customers/{customer_code}` | One customer (exact, case-sensitive; space = `%20`) | 200 | 400, 404, 503 |

Unknown URLs give 404 and other methods give 405.

### Examples
```
curl.exe http://127.0.0.1:8000/api/v1/customers/Customer%20Code%201
```
```json
{
  "status": "success",
  "data": {"customer_code": "Customer Code 1", "invoice_count": 32,
           "line_subtotal": "47906.00", "tax_amount": "5450.14", "invoice_total": "53356.14"},
  "meta": {"source": "practice-data.csv", "total_records": 160,
           "valid_records": 160, "invalid_records": 0}
}
```
`GET /api/v1/customers/Customer%20Code%2099` returns HTTP 404:
```json
{"status": "error",
 "error": {"code": "customer_not_found", "message": "No valid invoices found for this customer code."}}
```

### Calculations
Per valid invoice (same as Task 2): `line_subtotal = round(quantity x unit_price)`,
`tax_amount = round(line_subtotal x tax_rate / 100)`, `invoice_total = line_subtotal + tax_amount`,
rounded half-up to 2 places. A customer figure is the sum over that customer's valid invoices;
`invoice_count` is how many there are. Money is returned as text to avoid float errors.

### Customer results (practice data, 32 invoices each)
| Customer | Subtotal | Tax | Total |
|---|---|---|---|
| Customer Code 1 | 47906.00 | 5450.14 | 53356.14 |
| Customer Code 2 | 59406.00 | 6056.93 | 65462.93 |
| Customer Code 3 | 56764.00 | 4918.99 | 61682.99 |
| Customer Code 4 | 43976.00 | 3942.89 | 47918.89 |
| Customer Code 5 | 50767.00 | 5224.61 | 55991.61 |

### Testing
```
python -m unittest discover -s tests -v
python tests/run_task3_validation.py
```
T01, T02 and T03 PASS and 18 unit tests pass (12 from Tasks 1-2, 6 new), **run on Linux, Python 3.12.3**.
**Task 3 was tested successfully on Windows using Python 3.15.2 on 26 December 2026.** The Task 3 runner rewrites only Task 3 files
(results, evidence, `logs/api.log`, the two JSON outputs). The Task 1 and 2 runners rewrite their
own earlier evidence, so run them on a copy of the project if you want to keep it unchanged.

Screenshots in `evidence/task3/` were captured on Linux from the running server (the `/docs` scripts were
served from a local copy during capture). `07-validation-results.png` is a rendering of the results CSV.

### Task 3 files
`src/reporting_api.py`, `tests/test_reporting_api.py`, `tests/run_task3_validation.py`,
`tests/task3-validation-results.csv`, `output/invoice-summary.json`, `output/api-response.json`,
`logs/api.log`, `evidence/task3/`.

## Assumptions
See `docs/assumptions.md`.

## Limitations
- Rows and ids are held in memory, so very large files are not the target.
- No currency handling or check of customer codes.
- One line item per invoice record; no discounts or credit notes.
- On a file-level error, outputs from an earlier run stay in place. Check the log.
- Task 4 (install, CLI and tests) was run on Linux only, not on Windows.
- A repeated `invoice_id` is rejected even if its first row was itself invalid.
- `serve` accepts connections from this computer only; there is no `--host` option.
- After a regular (non-editable) install, start the API with `invoice-tool serve`; the older
  `python -m uvicorn ... --app-dir src` command is for running from the project folder.
- The API has no authentication, rate limiting or pagination; run it locally only.
- The data file is re-read on every request, which suits small files only.
- `/health` does not check the data file.
- The `/docs` page lists a default 422 response and marks 404/503 as "Undocumented"; the endpoint table above is correct.


## Task 4: Package and Test Tool

### Install (Windows Command Prompt, from the project folder)
```
python -m venv .venv
.venv\Scripts\activate
python -m pip install ".[test]"
invoice-tool --help
```
Python 3.10 or newer and internet access for pip are needed. `[test]` adds HTTPX for the tests; leave it
out to install the tool only. PowerShell: `.venv\Scripts\Activate.ps1`. Linux/macOS: `python3` and
`source .venv/bin/activate`. After changing source code, run the install command again.

### Package configuration
`pyproject.toml` names the package `invoice-processing-system` 1.0.0, installs the four modules in `src/`
and creates the `invoice-tool` command. FastAPI and Uvicorn use the same pins as `requirements.txt`.

### CLI usage
```
invoice-tool parse --input data\practice-data.csv
invoice-tool validate --input data\practice-data.csv --output-dir my-output --log my-output\run.log
invoice-tool report --input data\practice-data.csv
invoice-tool report --input data\practice-data.csv --customer "Customer Code 1"
invoice-tool serve --input data\practice-data.csv --port 8000
```
- `parse` and `validate` write the Task 1 and Task 2 output files (default folders `output/` and `logs/`,
  relative to where you run the command, so from the project folder they overwrite the saved outputs).
- `report` prints JSON and writes nothing. `serve` starts the Task 3 API; stop it with Ctrl+C.
- Exit codes: 0 success (some rows may still be rejected), 1 file error or unknown customer, 2 bad usage.

### Empty and duplicate records
| Input | Behaviour |
|---|---|
| Empty file or header only | Exit 1, no output files |
| Blank line or row of empty fields | Row rejected with its line number and reason |
| Repeated `invoice_id` | First row kept, later rows rejected and not summed |

### Testing
```
python -m unittest discover -s tests -v
python tests/run_task4_validation.py
```
27 tests pass (18 from Tasks 1-3, 9 new) and T01-T05 pass, **run on Linux, Python 3.12.3**.
The runner installs into a temporary environment and rewrites only `evidence/task4/` and
`tests/task4-validation-results.csv`. See `docs/task4-validation-report.md`.

## Possible future improvements
- Run the tests automatically on Windows and Linux with CI.
- Group the modules into one Python package if the project grows.
