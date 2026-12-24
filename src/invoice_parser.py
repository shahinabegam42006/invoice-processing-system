"""Parse an invoice CSV with explicit types and report invalid rows.

Usage: python src/invoice_parser.py [--input FILE] [--output-dir DIR] [--log FILE]
"""

from __future__ import annotations

import argparse
import csv
import logging
import re
import sys
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ("invoice_id", "date", "customer_code",
          "quantity", "unit_price", "tax_rate")
ERROR_FIELDS = ("row_number", "reason", *FIELDS, "extra_values")
ISO_PATTERN = re.compile(
    r"\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}(:\d{2})?([+-]\d{2}:\d{2})?)?")
INTEGER_PATTERN = re.compile(r"-?[0-9]+")
DECIMAL_PATTERN = re.compile(r"-?[0-9]+(\.[0-9]+)?")

logger = logging.getLogger("invoice_parser")


class InputError(Exception):
    """The input file as a whole cannot be processed."""


@dataclass(frozen=True)
class Invoice:
    """One typed invoice record."""

    invoice_id: str
    date: date | datetime
    customer_code: str
    quantity: int
    unit_price: Decimal
    tax_rate: Decimal


@dataclass
class ParseResult:
    """Typed invoices, their original text, and rejected rows."""

    invoices: list[Invoice] = field(default_factory=list)
    valid_rows: list[dict[str, str]] = field(default_factory=list)
    invalid_rows: list[dict[str, str]] = field(default_factory=list)

    @property
    def total(self) -> int:
        return len(self.valid_rows) + len(self.invalid_rows)


def parse_date(text: str) -> date | datetime:
    """Parse an ISO date or date-time; raise ValueError otherwise."""
    if not ISO_PATTERN.fullmatch(text):
        raise ValueError(text)
    if len(text) == 10:
        return date.fromisoformat(text)
    return datetime.fromisoformat(text)


def parse_row(row: dict[str, str]) -> tuple[Invoice | None, list[str]]:
    """Convert one row of text to an Invoice, or return all its problems."""
    errors = [f"{name}: missing value" for name in FIELDS
              if not row[name].strip()]
    values: dict = {}

    for name in ("invoice_id", "customer_code"):
        if row[name] != row[name].strip():
            errors.append(f"{name}: leading or trailing spaces")
        values[name] = row[name]

    if row["date"].strip():
        try:
            values["date"] = parse_date(row["date"])
        except ValueError:
            errors.append("date: not a valid ISO date/time")

    if row["quantity"].strip():
        if not INTEGER_PATTERN.fullmatch(row["quantity"]):
            errors.append("quantity: not a whole number")
        else:
            values["quantity"] = int(row["quantity"])
            if values["quantity"] <= 0:
                errors.append("quantity: must be greater than 0")

    for name in ("unit_price", "tax_rate"):
        if not row[name].strip():
            continue
        if not DECIMAL_PATTERN.fullmatch(row[name]):
            errors.append(f"{name}: not a plain decimal number")
            continue
        values[name] = Decimal(row[name])
        if values[name] < 0:
            errors.append(f"{name}: must not be negative")
        elif name == "tax_rate" and values[name] > 100:
            errors.append("tax_rate: must not exceed 100")

    if errors:
        return None, errors
    return Invoice(**values), []


def parse_file(path: Path) -> ParseResult:
    """Read the CSV at *path* without modifying it."""
    if not path.is_file():
        raise InputError(f"Input file not found: {path.name}")

    result = ParseResult()
    first_seen: dict[str, int] = {}
    try:
        with path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle, strict=True)
            header = next(reader, None)
            if header is None:
                raise InputError(f"Input file is empty: {path.name}")
            if tuple(header) != FIELDS:
                raise InputError(
                    f"Unexpected header {header}; expected {list(FIELDS)}")

            for cells in reader:
                number = reader.line_num
                padded = cells + [""] * (len(FIELDS) - len(cells))
                row = dict(zip(FIELDS, padded))
                extra = cells[len(FIELDS):]

                if len(cells) != len(FIELDS):
                    invoice = None
                    errors = [f"malformed row: expected {len(FIELDS)} "
                              f"columns, found {len(cells)}"]
                else:
                    invoice, errors = parse_row(row)

                key = row["invoice_id"].strip()
                if key in first_seen:
                    errors.append("invoice_id: duplicate of line "
                                  f"{first_seen[key]}")
                elif key:
                    first_seen[key] = number

                if errors:
                    reason = "; ".join(errors)
                    logger.warning("Line %d rejected: %s", number, reason)
                    result.invalid_rows.append({
                        "row_number": str(number), "reason": reason, **row,
                        "extra_values": "|".join(extra)})
                else:
                    result.invoices.append(invoice)
                    result.valid_rows.append(row)
    except UnicodeDecodeError as exc:
        raise InputError("Input file is not valid UTF-8 text") from exc
    except csv.Error as exc:
        raise InputError(f"Broken CSV near line {reader.line_num}: {exc}"
                         ) from exc
    except OSError as exc:
        raise InputError(f"Cannot read input file: {exc.strerror}") from exc

    if result.total == 0:
        raise InputError(f"Input file has a header but no records: {path.name}")
    return result


def write_csv(path: Path, columns: tuple[str, ...],
              rows: list[dict[str, str]]) -> None:
    """Write rows to a CSV file, always including the header."""
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def setup_logging(log_path: Path) -> None:
    """Send log messages to the console and to *log_path* (overwritten)."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    for handler in list(logger.handlers):
        handler.close()
        logger.removeHandler(handler)
    for handler in (logging.StreamHandler(),
                    logging.FileHandler(log_path, "w", encoding="utf-8")):
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)


def main(argv: list[str] | None = None) -> int:
    """Run the parser. Return 0 on success and 1 on an input/output error."""
    parser = argparse.ArgumentParser(description="Parse an invoice CSV.")
    parser.add_argument("--input", type=Path,
                        default=ROOT / "data" / "practice-data.csv")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "output")
    parser.add_argument("--log", type=Path,
                        default=ROOT / "logs" / "parser.log")
    args = parser.parse_args(argv)

    parsed_path = args.output_dir / "parsed-invoices.csv"
    invalid_path = args.output_dir / "invalid-records.csv"
    protected = args.input.resolve()
    if protected in (p.resolve() for p in (parsed_path, invalid_path,
                                           args.log)):
        print("ERROR: output or log path would overwrite the input file",
              file=sys.stderr)
        return 1

    try:
        setup_logging(args.log)
        logger.info("Reading %s", args.input.name)
        result = parse_file(args.input)
        args.output_dir.mkdir(parents=True, exist_ok=True)
        write_csv(parsed_path, FIELDS, result.valid_rows)
        write_csv(invalid_path, ERROR_FIELDS, result.invalid_rows)
    except InputError as exc:
        logger.error("%s. No output files were written.", exc)
        return 1
    except OSError as exc:
        print(f"ERROR: cannot write output: {exc}", file=sys.stderr)
        return 1

    logger.info("Finished: %d records, %d valid, %d invalid", result.total,
                len(result.valid_rows), len(result.invalid_rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
