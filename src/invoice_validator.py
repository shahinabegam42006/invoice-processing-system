"""Validate invoices with the Task 1 parser and compute totals for valid rows.

Usage: python src/invoice_validator.py [--input FILE] [--output-dir DIR] [--log FILE]
"""

from __future__ import annotations

import argparse
import sys
from decimal import MAX_EMAX, MAX_PREC, MIN_EMIN, ROUND_HALF_UP, Decimal, localcontext
from pathlib import Path

from invoice_parser import (ERROR_FIELDS, FIELDS, ROOT, InputError, Invoice,
                            logger, parse_file, setup_logging, write_csv)

CENT = Decimal("0.01")
TOTAL_FIELDS = ("line_subtotal", "tax_amount", "invoice_total")
VALID_NAME = "valid-invoices.csv"
INVALID_NAME = "validation-invalid-records.csv"
SUMMARY_NAME = "validation-summary.csv"


def money(value: Decimal) -> Decimal:
    """Round to 2 decimal places, halves away from zero."""
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def compute_totals(invoice: Invoice) -> dict[str, Decimal]:
    """Return subtotal, tax and total (project assumption, see docs)."""
    with localcontext() as context:
        context.prec, context.Emax, context.Emin = MAX_PREC, MAX_EMAX, MIN_EMIN
        subtotal = money(invoice.quantity * invoice.unit_price)
        # scaleb(-2) divides by 100 exactly.
        tax = money((subtotal * invoice.tax_rate).scaleb(-2))
        return dict(zip(TOTAL_FIELDS, (subtotal, tax, subtotal + tax)))


def validate(input_path: Path, output_dir: Path) -> dict[str, str]:
    """Validate *input_path*, write the three outputs and return the summary."""
    result = parse_file(input_path)

    # Only rows accepted by the parser are calculated or summed.
    valid_rows = []
    sums = dict.fromkeys(TOTAL_FIELDS, Decimal("0.00"))
    with localcontext() as context:
        context.prec = 100  # keep the sums exact
        for invoice, row in zip(result.invoices, result.valid_rows):
            totals = compute_totals(invoice)
            for name, value in totals.items():
                sums[name] += value
            valid_rows.append(
                {**row, **{name: f"{value:f}" for name, value in totals.items()}})

    summary = {
        "input_file": input_path.name,
        "total_records": str(result.total),
        "valid_records": str(len(valid_rows)),
        "invalid_records": str(len(result.invalid_rows)),
        **{f"sum_{name}": f"{value:f}" for name, value in sums.items()},
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(output_dir / VALID_NAME, FIELDS + TOTAL_FIELDS, valid_rows)
    write_csv(output_dir / INVALID_NAME, ERROR_FIELDS, result.invalid_rows)
    write_csv(output_dir / SUMMARY_NAME, ("metric", "value"),
              [{"metric": k, "value": v} for k, v in summary.items()])
    return summary


def main(argv: list[str] | None = None) -> int:
    """Run validation. Return 0 on success and 1 on an input/output error."""
    parser = argparse.ArgumentParser(description="Validate an invoice CSV.")
    parser.add_argument("--input", type=Path,
                        default=ROOT / "data" / "practice-data.csv")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "output")
    parser.add_argument("--log", type=Path,
                        default=ROOT / "logs" / "validation.log")
    args = parser.parse_args(argv)

    targets = [args.output_dir / name
               for name in (VALID_NAME, INVALID_NAME, SUMMARY_NAME)]
    if args.input.resolve() in (p.resolve() for p in (*targets, args.log)):
        print("ERROR: output or log path would overwrite the input file",
              file=sys.stderr)
        return 1

    try:
        setup_logging(args.log)
        logger.info("Validating %s", args.input.name)
        summary = validate(args.input, args.output_dir)
        logger.info(
            "Finished: %s records, %s valid, %s invalid; grand total %s",
            summary["total_records"], summary["valid_records"],
            summary["invalid_records"], summary["sum_invoice_total"])
        return 0
    except InputError as exc:
        logger.error("%s. No output files were written.", exc)
        return 1
    except OSError as exc:
        print(f"ERROR: cannot write output: {exc}", file=sys.stderr)
        return 1
    finally:
        # Release the log file (Windows cannot delete an open file).
        for handler in list(logger.handlers):
            handler.close()
            logger.removeHandler(handler)


if __name__ == "__main__":
    sys.exit(main())
