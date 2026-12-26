"""Automated tests for the Task 3 reporting API."""

import csv
import os
import sys
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fastapi.testclient import TestClient  # noqa: E402

from reporting_api import app  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures"
COLUMNS = ("line_subtotal", "tax_amount", "invoice_total")
ROUTES = ("/api/v1/summary", "/api/v1/customers",
          "/api/v1/customers/Customer%20Code%201")


def task2_rows():
    path = ROOT / "output" / "valid-invoices.csv"
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def use_data(path):
    return mock.patch.dict(os.environ, {"INVOICE_DATA_FILE": str(path)})


class ReportingApiTests(unittest.TestCase):
    def setUp(self):
        patcher = use_data(ROOT / "data" / "practice-data.csv")
        patcher.start()
        self.addCleanup(patcher.stop)
        self.client = TestClient(app)

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"], {"service": "running"})

    def test_summary_matches_task2_summary(self):
        path = ROOT / "output" / "validation-summary.csv"
        with path.open(encoding="utf-8", newline="") as handle:
            saved = {r["metric"]: r["value"] for r in csv.DictReader(handle)}
        body = self.client.get("/api/v1/summary").json()
        for name in COLUMNS:
            self.assertEqual(body["data"][name], saved[f"sum_{name}"])
        for name in ("total_records", "valid_records", "invalid_records"):
            self.assertEqual(body["meta"][name], int(saved[name]))

    def test_every_customer_matches_task2_rows(self):
        rows = task2_rows()
        listed = self.client.get("/api/v1/customers").json()["data"]
        self.assertEqual([c["customer_code"] for c in listed],
                         sorted({r["customer_code"] for r in rows}))
        for item in listed:
            code = item["customer_code"]
            own = [r for r in rows if r["customer_code"] == code]
            self.assertEqual(item["invoice_count"], len(own))
            for name in COLUMNS:
                self.assertEqual(Decimal(item[name]),
                                 sum(Decimal(r[name]) for r in own))
            single = self.client.get(f"/api/v1/customers/{code}")
            self.assertEqual(single.status_code, 200)
            self.assertEqual(single.json()["data"], item)

    def assert_error(self, response, status, code):
        self.assertEqual(response.status_code, status)
        self.assertEqual(response.json()["status"], "error")
        self.assertEqual(response.json()["error"]["code"], code)

    def test_request_errors(self):
        self.assert_error(self.client.get("/api/v1/customers/Nobody"),
                          404, "customer_not_found")
        self.assert_error(self.client.get("/api/v1/customers/customer code 1"),
                          404, "customer_not_found")
        for url in ROUTES:
            self.assert_error(self.client.get(url + "?month=1"),
                              400, "invalid_request")
            self.assert_error(self.client.post(url),
                              405, "method_not_allowed")
        self.assert_error(self.client.get("/api/v1/unknown"), 404, "not_found")
        self.assert_error(self.client.get("/api/v1/customers/"),
                          404, "not_found")

    def test_unavailable_data(self):
        missing = FIXTURES / "does-not-exist.csv"
        for path in (FIXTURES / "synthetic-empty.csv", missing, FIXTURES):
            with use_data(path):
                for url in ROUTES:
                    response = self.client.get(url)
                    self.assert_error(response, 503, "data_unavailable")
                    self.assertNotIn(str(ROOT), response.text)

    def test_invalid_rows_are_counted_not_summed(self):
        with use_data(FIXTURES / "synthetic-task3-constraints.csv"):
            body = self.client.get("/api/v1/summary").json()
            self.assertEqual(body["meta"]["invalid_records"], 1)
            self.assertEqual(body["data"]["invoice_total"], "22.00")
            self.assert_error(
                self.client.get("/api/v1/customers/SYNTHETIC-CUSTOMER-B"),
                404, "customer_not_found")


if __name__ == "__main__":
    unittest.main()
