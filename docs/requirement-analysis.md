# Task 1 requirement analysis (written before implementation)

## Purpose
Read a synthetic invoice CSV with explicit types, keep good rows, report bad rows with reasons, and log the run.
It is the input layer for Tasks 2-4.

## Sources used
Learning Guide PDF, Submission Checklist PDF, data-dictionary.csv, practice-data.csv, mock-input.json.
**Not supplied:** Task Brief PDF, validation-template.csv.

## Requirements
1. Read CSV with explicit types; log malformed rows.
2. Use the six fields; do not silently replace missing values.
3. Create a work file and record input assumptions before changes.
4. Test normal, empty/missing and constraint-violation cases with expected, observed and evidence.
5. Deliver parser and log; README/report with tools, steps, assumptions, limitations.
6. No secrets or real records; label sample data synthetic; keep input unchanged.

## Fields
| Field | Parsed type | What the data dictionary documents |
|---|---|---|
| invoice_id | str | Synthetic identifier; preserve as text |
| date | date/datetime | ISO date/time |
| customer_code | str | Fictional customer code |
| quantity | int | "Quantity" (no type or range given) |
| unit_price | Decimal | "Unit price" (no currency or range given) |
| tax_rate | Decimal | "Tax rate" (no unit or range given) |

Only two constraints are documented: invoice_id stays text, and date is ISO. All other rules are assumptions.

## Deliverables
| Requirement | Deliverable |
|---|---|
| Parser | src/invoice_parser.py |
| Log | logs/parser.log |
| Outputs | output/parsed-invoices.csv, output/invalid-records.csv |
| Assumptions | docs/assumptions.md |
| Three tests with evidence | tests/validation-results.csv, evidence/ |
| Documentation | README.md, docs/validation-report.md |

## Practice file facts
160 records, 6 fields, dates 2026-01-01 to 2026-05-30. mock-input.json holds the same 160 records.

# Task 2 requirement analysis

All seven supplied files were used: task brief, learning guide, submission checklist, data dictionary,
mock input, practice data and validation template.

| Requirement | Deliverable |
|---|---|
| Validate positive quantities | src/invoice_validator.py, using the Task 1 parser |
| Totals with decimal arithmetic | output/valid-invoices.csv, validation-summary.csv |
| Begin from the preceding task output | Imports parse_file from Task 1 |
| Three cases with expected, observed, evidence (template columns) | tests/task2-validation-results.csv, evidence/task2/ |
| Original input, working output, explanation of changes | data/, output/, this file and README |
| Setup, assumptions, limitations | README.md, docs/assumptions.md |
| No secrets or personal data; synthetic data labelled | SYNTHETIC- ids and file names |

**Changes from Task 1:** new validator, tests, fixture, outputs, log and evidence. No Task 1 source,
test, output or evidence file was changed.

# Task 3 requirement analysis

Sources: the seven supplied Task 3 files.

| Requirement | Deliverable |
|---|---|
| Reporting API: summary by customer | src/reporting_api.py |
| Errors for invalid requests | JSON errors with status codes |
| Begin from preceding output | Imports the Task 1 parser and Task 2 calculation; tests compare with Task 2 output |
| Three cases, template columns | tests/task3-validation-results.csv, evidence/task3/ |
| Original-to-output workflow | data/ -> parser -> validator functions -> API -> output/*.json |
| Setup, assumptions, limitations | README.md, docs/assumptions.md |
| Synthetic data, no secrets | SYNTHETIC- ids and file names |
