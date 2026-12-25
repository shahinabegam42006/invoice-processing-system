# Assumptions and decisions

Documented by the data dictionary: invoice_id is preserved as text; date is ISO date/time.
Everything else below is an assumption of this project.

| Topic | Decision | Why |
|---|---|---|
| invoice_id | Text, no pattern enforced | The dictionary requires text but gives no format rule |
| date | `YYYY-MM-DD`, optionally with `HH:MM[:SS]` and `+HH:MM` offset; must be a real calendar date | A strict subset of ISO 8601 that behaves the same across Python versions; `Z` and compact forms are rejected |
| customer_code | Text, no list of allowed codes | No list is supplied |
| quantity | Whole number greater than 0 | All practice values are whole and positive; returns/credit notes are not described |
| unit_price | Decimal, 0 or more, no currency | Decimal avoids float rounding in money; currency is not stated |
| tax_rate | Percentage from 0 to 100 (15 means 15%) | Practice values run from 0 to 18, which reads as percent |
| Number format | Plain digits only; no commas, symbols, spaces, exponent, NaN | Avoids guessing what the writer meant |
| Missing values | Row rejected; nothing filled in | The guide forbids silent replacement |
| Text spaces | Leading/trailing spaces in invoice_id or customer_code reject the row | Trimming would change source values |
| Malformed row | Wrong column count: rejected and reported, extra cells kept in `extra_values`; a short row is padded with blanks in the report only | Keeps evidence for review |
| Blank line | Reported as a malformed row | Nothing is dropped silently |
| Broken quoting | Whole file rejected | Later row boundaries cannot be trusted |
| Duplicate invoice_id | First occurrence is checked normally; later ones are rejected, even if the first was invalid | The id is treated as unique; a person should resolve repeats |
| Header | Exact six names in the given order | Protects against shifted columns |
| Encoding | UTF-8, with or without BOM | Excel on Windows may add a BOM |
| Reruns | Outputs and log are overwritten; on a file-level error old outputs are left untouched | Reproducible runs. Check the log before using outputs |

## Task 2

**Official rules (supplied files):** quantity must be positive; totals use decimal arithmetic; missing
values are not silently replaced; invoice_id is kept as text; date is ISO date/time.

**Assumptions** (not stated in the supplied files):

| Topic | Decision | Why |
|---|---|---|
| Subtotal | quantity x unit_price | No formula is supplied; this is the usual meaning of the fields |
| Tax | subtotal x tax_rate / 100, tax added on top | Treats unit_price as tax-exclusive and tax_rate as a percentage |
| Total | subtotal + tax | Follows from the two rows above |
| Rounding | Subtotal and tax each rounded to 2 places, half-up, per invoice; tax is taken on the rounded subtotal | A defined rule is needed for decimal money values |
| Sums | Sum of the rounded per-invoice values | So the summary matches the rows |
| Currency | None shown | None is stated |
| Number types | Decimal and int only, never float | Avoids binary rounding errors |
| Validation rules | All Task 1 decisions above apply unchanged | One parser, one behaviour |
| Duplicates | Later repeats of an invoice_id are rejected and not summed | Avoids counting an invoice twice; not an official rule |
| Invalid rows | Never calculated or summed | Their values cannot be trusted |
