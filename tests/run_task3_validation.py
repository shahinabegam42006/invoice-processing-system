"""Run Task 3 cases T01-T03 against a real local server and save evidence.

Usage: python tests/run_task3_validation.py
"""

import csv
import hashlib
import json
import os
import platform
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from datetime import datetime
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "practice-data.csv"
FIXTURES = ROOT / "tests" / "fixtures"
EVIDENCE = ROOT / "evidence" / "task3"
LOG = ROOT / "logs" / "api.log"
COLUMNS = ("line_subtotal", "tax_amount", "invoice_total")
# Ignore any system proxy: every request goes to this machine.
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def fetch(base, path):
    """Return (status code, JSON body) for a GET request."""
    try:
        with OPENER.open(base + path, timeout=5) as reply:
            return reply.status, json.load(reply)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)


@contextmanager
def server(data_file):
    """Start Uvicorn on a free port for one data file."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    env = {**os.environ, "INVOICE_DATA_FILE": str(data_file),
           "INVOICE_API_LOG": str(LOG)}
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "reporting_api:app", "--app-dir",
         str(ROOT / "src"), "--port", str(port), "--log-level", "warning"],
        env=env, cwd=ROOT, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(100):
            try:
                fetch(base, "/health")
                break
            except OSError:
                time.sleep(0.1)
        else:
            raise RuntimeError("server did not start")
        yield base
    finally:
        process.terminate()
        process.wait(timeout=10)


def expected_from_task2():
    """Group the actual Task 2 output independently of the API code."""
    path = ROOT / "output" / "valid-invoices.csv"
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    result = {}
    for row in rows:
        item = result.setdefault(row["customer_code"], {
            "customer_code": row["customer_code"], "invoice_count": 0,
            **{name: Decimal("0.00") for name in COLUMNS}})
        item["invoice_count"] += 1
        for name in COLUMNS:
            item[name] += Decimal(row[name])
    return [{k: str(v) if isinstance(v, Decimal) else v
             for k, v in result[code].items()} for code in sorted(result)]


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def main():
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    LOG.unlink(missing_ok=True)
    results = []
    stamp = (f"Run: {datetime.now():%Y-%m-%d %H:%M}, "
             f"{platform.system()}, Python {platform.python_version()}")

    def record(case, name, expected, observed, passed, detail):
        status = "PASS" if passed else "FAIL"
        (EVIDENCE / f"{case}.txt").write_text(
            f"{case}: {name}\n{stamp}\nExpected: {expected}\n"
            f"Observed: {observed}\nResult: {status}\n\n{detail}\n",
            encoding="utf-8")
        results.append([case, name, expected, observed, status,
                        f"evidence/task3/{case}.txt"])

    def show(path, status, body):
        return f"GET {path}\nHTTP {status}\n{json.dumps(body, indent=2)}\n"

    before = hashlib.sha256(DATA.read_bytes()).hexdigest()
    with server(DATA) as base:
        code1, listing = fetch(base, "/api/v1/customers")
        code2, overall = fetch(base, "/api/v1/summary")
        one_path = "/api/v1/customers/Customer%20Code%201"
        code3, one = fetch(base, one_path)
    same = listing["data"] == expected_from_task2()
    unchanged = before == hashlib.sha256(DATA.read_bytes()).hexdigest()
    total = overall["data"]["invoice_total"]
    record("T01", "Normal input",
           "HTTP 200; 5 customers match Task 2 output; grand total "
           "284412.56; input unchanged",
           f"HTTP {code1}/{code2}/{code3}; {len(listing['data'])} customers "
           f"{'match' if same else 'DO NOT match'} Task 2 output; grand total "
           f"{total}; input {'unchanged' if unchanged else 'CHANGED'}",
           (code1, code2, code3) == (200, 200, 200) and same and unchanged
           and len(listing["data"]) == 5 and total == "284412.56",
           show("/api/v1/customers", code1, listing)
           + show("/api/v1/summary", code2, overall)
           + show(one_path, code3, one))
    write_json(ROOT / "output" / "invoice-summary.json",
               {"overall": overall, "customers": listing["data"]})

    observed, detail, passed = [], "", True
    for label, path in (("empty", FIXTURES / "synthetic-empty.csv"),
                        ("missing", FIXTURES / "does-not-exist.csv")):
        with server(path) as base:
            code, body = fetch(base, "/api/v1/customers")
            alive, _ = fetch(base, "/health")
        error = body.get("error", {}).get("code")
        passed &= (code, alive, error) == (503, 200, "data_unavailable")
        observed.append(f"{label}: HTTP {code} {error}, health {alive}")
        detail += f"[{label} data]\n" + show("/api/v1/customers", code, body)
    record("T02", "Missing or empty input",
           "both: HTTP 503 data_unavailable; server stays up (health 200)",
           " | ".join(observed), passed, detail)

    observed, detail, codes, examples = [], "", [], []
    with server(DATA) as base:
        for path in ("/api/v1/customers/Customer%20Code%2099",
                     "/api/v1/summary?month=1"):
            code, body = fetch(base, path)
            codes.append(code)
            observed.append(f"HTTP {code} {body['error']['code']}")
            detail += show(path, code, body)
            examples.append({"request": f"GET {path}", "status_code": code,
                             "body": body})
    with server(FIXTURES / "synthetic-task3-constraints.csv") as base:
        code, body = fetch(base, "/api/v1/summary")
    bad = body["meta"]["invalid_records"]
    amount = body["data"]["invoice_total"]
    observed.append(f"synthetic zero quantity: HTTP {code}, {bad} invalid, "
                    f"total {amount}")
    detail += "[synthetic data]\n" + show("/api/v1/summary", code, body)
    record("T03", "Constraint violation",
           "unknown customer 404; query parameter 400; synthetic bad row "
           "counted as 1 invalid and not summed (total 22.00)",
           " | ".join(observed),
           codes == [404, 400] and (code, bad, amount) == (200, 1, "22.00"),
           detail)
    write_json(ROOT / "output" / "api-response.json", [
        {"request": "GET " + one_path, "status_code": code3, "body": one},
        *examples])

    with (ROOT / "tests" / "task3-validation-results.csv").open(
            "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["test_id", "test_case", "expected", "observed",
                         "pass_fail", "evidence"])
        writer.writerows(results)
    for row in results:
        print(row[0], row[4], "-", row[3])
    return 0 if all(row[4] == "PASS" for row in results) else 1


if __name__ == "__main__":
    sys.exit(main())
