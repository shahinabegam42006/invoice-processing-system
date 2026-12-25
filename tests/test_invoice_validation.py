"""Task 2 unit tests. Run: python -m unittest discover -s tests -v"""

import contextlib
import csv
import io
import json
import sys
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from invoice_parser import FIELDS, Invoice  # noqa: E402
from invoice_validator import compute_totals, main, validate  # noqa: E402

DATA = ROOT / "data" / "practice-data.csv"
FIXTURE = ROOT / "tests" / "fixtures" / "synthetic-task2-constraints.csv"


def totals(quantity, price, rate):
    invoice = Invoice("SYNTHETIC", date(2026, 1, 1), "SYNTHETIC",
                      quantity, Decimal(price), Decimal(rate))
    return [str(v) for v in compute_totals(invoice).values()]


def read(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


class ValidationTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def test_formula(self):
        self.assertEqual(totals(7, "115", "15"), ["805.00", "120.75", "925.75"])

    def test_half_up_rounding(self):
        self.assertEqual(totals(1, "0.50", "1"), ["0.50", "0.01", "0.51"])
        self.assertEqual(totals(1, "2.675", "0"), ["2.68", "0.00", "2.68"])

    def test_large_value_stays_exact(self):
        price = "1234567890123456789012345678901.23"
        self.assertEqual(totals(1, price, "0")[2], price)

    def test_invalid_rows_excluded_from_totals(self):
        summary = validate(FIXTURE, self.folder)
        self.assertEqual(summary["valid_records"], "1")
        self.assertEqual(summary["invalid_records"], "4")
        self.assertEqual(summary["sum_invoice_total"], "22.01")
        self.assertEqual(len(read(self.folder / "valid-invoices.csv")), 1)

    def test_multiple_errors_reported(self):
        validate(FIXTURE, self.folder)
        reason = read(self.folder / "validation-invalid-records.csv")[2]["reason"]
        for part in ("customer_code: missing", "quantity: must be",
                     "tax_rate: must not exceed"):
            self.assertIn(part, reason)

    def test_mock_input_gives_same_totals(self):
        records = json.loads(
            (ROOT / "data" / "mock-input.json").read_text(encoding="utf-8-sig"),
            parse_float=Decimal)
        path = self.folder / "mock.csv"
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(records)
        validate(path, self.folder / "mock")
        validate(DATA, self.folder / "csv")
        self.assertEqual(read(self.folder / "mock" / "valid-invoices.csv"),
                         read(self.folder / "csv" / "valid-invoices.csv"))

    def test_input_cannot_be_overwritten(self):
        path = self.folder / "valid-invoices.csv"
        path.write_bytes(DATA.read_bytes())
        with contextlib.redirect_stderr(io.StringIO()):
            code = main(["--input", str(path), "--output-dir", str(self.folder),
                         "--log", str(self.folder / "run.log")])
        self.assertEqual(code, 1)
        self.assertEqual(path.read_bytes(), DATA.read_bytes())


if __name__ == "__main__":
    unittest.main()
