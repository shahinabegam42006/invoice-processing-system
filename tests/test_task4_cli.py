"""Task 4 tests: CLI, empty records, duplicate records, Tasks 1-3 together."""

import contextlib
import csv
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fastapi.testclient import TestClient  # noqa: E402

from invoice_cli import main  # noqa: E402
from invoice_parser import FIELDS  # noqa: E402
from reporting_api import app  # noqa: E402

DATA = ROOT / "data" / "practice-data.csv"
FIXTURES = ROOT / "tests" / "fixtures"
DUPLICATES = FIXTURES / "synthetic-task4-duplicates.csv"
EMPTY_ROWS = FIXTURES / "synthetic-task4-empty-records.csv"


def read(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


class CliTestCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = main([str(a) for a in args])
            except SystemExit as exc:  # argparse usage errors and --help
                code = exc.code
        return code, out.getvalue(), err.getvalue()

    def run_files(self, command, source):
        return self.run_cli(command, "--input", source,
                            "--output-dir", self.folder,
                            "--log", self.folder / "run.log")


class EmptyRecordTests(CliTestCase):
    def test_empty_and_header_only_files_write_nothing(self):
        for text in ("", ",".join(FIELDS) + "\n"):
            source = self.folder / "in.csv"
            source.write_text(text, encoding="utf-8")
            for command in ("parse", "validate"):
                with self.subTest(command=command, text=text):
                    self.assertEqual(self.run_files(command, source)[0], 1)
                    self.assertEqual(list(self.folder.glob("*-*.csv")), [])
            self.assertEqual(self.run_cli("report", "--input", source)[0], 1)

    def test_blank_rows_are_rejected_and_reported(self):
        self.assertEqual(self.run_files("validate", EMPTY_ROWS)[0], 0)
        rejected = read(self.folder / "validation-invalid-records.csv")
        self.assertEqual(len(rejected), 2)
        self.assertIn("missing value", rejected[0]["reason"])
        self.assertIn("found 0", rejected[1]["reason"])
        self.assertEqual(len(read(self.folder / "valid-invoices.csv")), 1)


class DuplicateRecordTests(CliTestCase):
    def test_first_is_kept_in_parse_and_validate(self):
        for command, name in (("parse", "invalid-records.csv"),
                              ("validate", "validation-invalid-records.csv")):
            with self.subTest(command=command):
                self.assertEqual(self.run_files(command, DUPLICATES)[0], 0)
                rejected = read(self.folder / name)
                self.assertEqual(len(rejected), 1)
                self.assertIn("duplicate of line 2", rejected[0]["reason"])

    def test_duplicate_is_not_summed_in_report_or_api(self):
        code, out, _ = self.run_cli("report", "--input", DUPLICATES)
        self.assertEqual(code, 0)
        cli = json.loads(out)
        self.assertEqual(cli["data"]["summary"]["invoice_total"], "27.00")
        self.assertEqual(cli["meta"]["invalid_records"], 1)
        with mock.patch.dict(os.environ,
                             {"INVOICE_DATA_FILE": str(DUPLICATES)}):
            api = TestClient(app).get("/api/v1/summary").json()
        self.assertEqual(api["data"], cli["data"]["summary"])


class CliBehaviourTests(CliTestCase):
    def test_tasks_1_to_3_agree_on_practice_data(self):
        self.assertEqual(self.run_files("parse", DATA)[0], 0)
        parsed = self.folder / "parsed-invoices.csv"
        self.assertEqual(self.run_files("validate", parsed)[0], 0)
        summary = {r["metric"]: r["value"] for r in
                   read(self.folder / "validation-summary.csv")}
        code, out, _ = self.run_cli("report", "--input", parsed)
        self.assertEqual(code, 0)
        total = json.loads(out)["data"]["summary"]["invoice_total"]
        self.assertEqual(total, summary["sum_invoice_total"])
        self.assertEqual(total, "284412.56")

    def test_one_customer_and_unknown_customer(self):
        args = ("report", "--input", DATA, "--customer")
        code, out, _ = self.run_cli(*args, "Customer Code 1")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["data"]["invoice_count"], 32)
        self.assertEqual(self.run_cli(*args, "Nobody")[0], 1)

    def test_missing_file(self):
        for command in ("report", "serve"):
            with self.subTest(command=command):
                code, _, err = self.run_cli(
                    command, "--input", self.folder / "none.csv")
                self.assertEqual(code, 1)
                self.assertIn("not found", err)
        for command in ("parse", "validate"):
            with self.subTest(command=command):
                self.assertEqual(
                    self.run_files(command, self.folder / "none.csv")[0], 1)

    def test_help_and_bad_usage(self):
        code, out, _ = self.run_cli("--help")
        self.assertEqual(code, 0)
        self.assertIn("serve", out)
        for args in ((), ("unknown",), ("parse",),
                     ("serve", "--input", DATA, "--port", "70000")):
            with self.subTest(args=args):
                self.assertEqual(self.run_cli(*args)[0], 2)

    def test_serve_passes_settings_to_uvicorn(self):
        with mock.patch.dict(os.environ), mock.patch("uvicorn.run") as run:
            code, _, _ = self.run_cli("serve", "--input", DATA, "--port", 8123)
            self.assertEqual(os.environ["INVOICE_DATA_FILE"], str(DATA))
        self.assertEqual(code, 0)
        run.assert_called_once_with("reporting_api:app", host="127.0.0.1",
                                    port=8123)


if __name__ == "__main__":
    unittest.main()
