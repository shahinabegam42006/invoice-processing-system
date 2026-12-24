# Invoice Processing System

## Overview
A small Python tool that reads invoice CSV files, converts fields to explicit types and reports bad rows.

## Internship context
Swynex Python Developer Internship, Task 1: **Parse Invoice CSV**. This is a simulated practice case.

## Objectives
- Read the CSV with explicit types
- Log malformed and invalid rows without changing the source
- Record three validation cases with evidence

## Technologies
Python (tested on 3.12.3), standard library only: csv, decimal, datetime, logging, pathlib, unittest.

## Structure
```
data/      practice-data.csv, data-dictionary.csv, mock-input.json
src/       invoice_parser.py
tests/     test_invoice_parser.py, run_validation.py, validation-results.csv, fixtures/
output/    parsed-invoices.csv, invalid-records.csv
logs/      parser.log
docs/      requirement-analysis.md, assumptions.md, validation-report.md
evidence/  console output of the test runs
```

## Input data
**Synthetic** practice data: 160 records with `invoice_id, date, customer_code, quantity, unit_price, tax_rate`.
`mock-input.json` holds the same records and is not read by Task 1.

## Features
Explicit types, all problems per row reported together, duplicate detection, empty/missing/bad-header
handling, separate output files, log file, source file never written to.

## Installation
Install Python 3.10 or newer, then download or clone the repository. No packages are needed.

## Run (from the project folder)
Windows (use `python3` on Linux/macOS):
```
python src/invoice_parser.py
python src/invoice_parser.py --input path\to\file.csv --output-dir output --log logs\parser.log
python tests/run_validation.py
python -m unittest discover -s tests -v
```
Exit code 0 means the file was processed (rows may still be rejected); 1 means a file-level error.
A run with a custom `--input` overwrites the default outputs unless you change `--output-dir` and `--log`.

## Outputs
- `output/parsed-invoices.csv`: valid rows with original field names and values
- `output/invalid-records.csv`: line number, reasons and original values (header only if none)
- `logs/parser.log`: rejected rows and summary counts for the latest run

## Validation results
T01 PASS, T02 PASS, T03 PASS. See `docs/validation-report.md`.

## Assumptions
See `docs/assumptions.md`.

## Limitations
- Rows and ids are held in memory, so very large files are not the target.
- No currency handling, totals or check of customer codes.
- Not yet tested on Windows.
- The Task Brief PDF and validation-template.csv were not available during development.

## Future stages (not implemented)
2. Automate Validation
3. Expose Reporting API
4. Package and Test Tool

Later tasks can import `parse_file` and `parse_row` from `src/invoice_parser.py`.
