# Task 4 requirement analysis

## Existing project
- `invoice_parser.py`: reads and checks rows (Task 1).
- `invoice_validator.py`: imports the parser, adds totals (Task 2).
- `reporting_api.py`: imports both, serves JSON with FastAPI (Task 3).
- Tests use `unittest`; 18 passed before any change.
- Compatibility issue: default paths are based on the module location, which is wrong after installation.
  The CLI passes paths explicitly, so the three modules are unchanged.

## Requirement to deliverable
| Requirement | Deliverable |
|---|---|
| CLI instructions | `src/invoice_cli.py`, README "CLI usage" |
| Tests for empty and duplicate records | `tests/test_task4_cli.py`, two synthetic fixtures |
| Packaged tool | `pyproject.toml` |
| Three or more validation cases with evidence | T01-T05, `evidence/task4/` |
| Inputs, assumptions, setup, limitations | README, `docs/` |
| Original-to-output workflow | `data/practice-data.csv` -> `invoice-tool validate` -> `output/` files |
