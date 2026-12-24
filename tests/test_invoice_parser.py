"""Unit tests. Run: python -m unittest discover -s tests -v"""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from invoice_parser import FIELDS, InputError, parse_file  # noqa: E402

HEADER = ",".join(FIELDS) + "\n"
GOOD = "INVOICE-0001,2026-01-01,Customer Code 1,7,115,15\n"


class ParserTests(unittest.TestCase):
    def parse_text(self, text):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "in.csv"
            path.write_text(text, encoding="utf-8")
            return parse_file(path)

    def reason(self, line):
        return self.parse_text(HEADER + line).invalid_rows[0]["reason"]

    def test_practice_file(self):
        result = parse_file(ROOT / "data" / "practice-data.csv")
        self.assertEqual((len(result.valid_rows), len(result.invalid_rows)),
                         (160, 0))
        self.assertEqual(result.invoices[0].invoice_id, "INVOICE-0001")

    def test_empty_missing_and_header_only(self):
        for text in ("", HEADER):
            with self.assertRaises(InputError):
                self.parse_text(text)
        with self.assertRaises(InputError):
            parse_file(ROOT / "no-such-file.csv")

    def test_bad_header_and_broken_quote(self):
        for text in ("a,b\n1,2\n", HEADER + 'INVOICE-1,"2026-01-01\n'):
            with self.assertRaises(InputError):
                self.parse_text(text)

    def test_rejections(self):
        cases = {
            GOOD.replace("2026-01-01", "2026-02-30"): "date",
            GOOD.replace(",7,", ",,"): "quantity: missing",
            GOOD.replace(",7,", ",2.5,"): "whole number",
            GOOD.replace(",115,", ",NaN,"): "unit_price",
            GOOD.replace(",15\n", ",101\n"): "exceed 100",
            "INVOICE-0001,2026-01-01\n": "malformed",
            GOOD.strip() + ",x\n": "malformed",
        }
        for line, expected in cases.items():
            with self.subTest(line=line):
                self.assertIn(expected, self.reason(line))

    def test_duplicate_keeps_first(self):
        result = self.parse_text(HEADER + GOOD + GOOD)
        self.assertEqual(len(result.valid_rows), 1)
        self.assertIn("duplicate", result.invalid_rows[0]["reason"])


if __name__ == "__main__":
    unittest.main()
