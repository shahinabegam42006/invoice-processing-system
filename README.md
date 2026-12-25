# Invoice Processing System

## Overview
A small Python tool that reads invoice CSV files, converts fields to explicit types, reports bad rows
and calculates totals for the valid invoices.

## Internship context
Swynex Python Developer Internship. This is a simulated practice case.

- Task 1, **Parse Invoice CSV**: completed
- Task 2, **Automate Validation**: implemented
- Tasks 3 and 4: not started

## Task 1 objectives
- Read the CSV with explicit types
- Log malformed and invalid rows without changing the source
- Record three validation cases with evidence

## Task 2 objectives
- Validate positive quantities (and the other documented rules)
- Compute invoice totals with decimal arithmetic
- Record three validation cases with evidence

## Technologies
Python (tested on 3.12.3), standard library only: csv, decimal, datetime, logging, pathlib, unittest.

## Structure
```
data/      practice-data.csv, data-dictionary.csv, mock-input.json
src/       invoice_parser.py, invoice_validator.py
tests/     test_invoice_parser.py, test_invoice_validation.py,
           run_validation.py (Task 1), run_task2_validation.py,
           validation-results.csv (Task 1), task2-validation-results.csv, fixtures/
output/    parsed-invoices.csv, invalid-records.csv (Task 1)
           valid-invoices.csv, validation-invalid-records.csv, validation-summary.csv (Task 2)
logs/      parser.log, validation.log
docs/      requirement-analysis.md, assumptions.md, validation-report.md
evidence/  Task 1 evidence; task2/ for Task 2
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
Install Python 3.10 or newer, then download or clone the repository. No packages are needed.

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

## Assumptions
See `docs/assumptions.md`.

## Limitations
- Rows and ids are held in memory, so very large files are not the target.
- No currency handling or check of customer codes.
- One line item per invoice record; no discounts or credit notes.
- On a file-level error, outputs from an earlier run stay in place. Check the log.
- Not yet tested on Windows.


## Future stages (not implemented)
3. Expose Reporting API
4. Package and Test Tool

Later tasks can import `parse_file` from `src/invoice_parser.py`, and `validate` and `compute_totals`
from `src/invoice_validator.py`.
