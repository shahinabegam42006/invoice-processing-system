"""Run T01-T03 through the command line and save real evidence.

Usage: python tests/run_validation.py
"""

import csv
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "practice-data.csv"
FIXTURES = ROOT / "tests" / "fixtures"


def run(input_path, work):
    """Run the parser; return exit code, console text and output rows."""
    done = subprocess.run(
        [sys.executable, str(ROOT / "src" / "invoice_parser.py"),
         "--input", str(input_path), "--output-dir", str(work / "out"),
         "--log", str(work / "run.log")],
        capture_output=True, text=True)
    rows = {}
    for name in ("parsed-invoices", "invalid-records"):
        path = work / "out" / f"{name}.csv"
        if path.exists():
            with path.open(encoding="utf-8", newline="") as handle:
                rows[name] = list(csv.DictReader(handle))
    return done.returncode, done.stderr, rows


def digest():
    return hashlib.sha256(DATA.read_bytes()).hexdigest()


def main():
    results = []
    evidence = ROOT / "evidence"
    evidence.mkdir(exist_ok=True)

    def record(case, name, source, expected, observed, passed, console):
        path = evidence / f"{case}.txt"
        path.write_text(
            f"{case}: {name}\nInput: {source}\nExpected: {expected}\n"
            f"Observed: {observed}\n\nConsole output:\n{console}",
            encoding="utf-8")
        results.append([case, name, source, expected, observed,
                        "PASS" if passed else "FAIL", f"evidence/{case}.txt"])

    with tempfile.TemporaryDirectory() as folder:
        base = Path(folder)

        before = digest()
        code, console, rows = run(DATA, base / "t01")
        valid = len(rows.get("parsed-invoices", []))
        invalid = len(rows.get("invalid-records", []))
        unchanged = before == digest()
        record("T01", "Normal input", "data/practice-data.csv",
               "exit 0; 160 valid; 0 invalid; input unchanged",
               f"exit {code}; {valid} valid; {invalid} invalid; input "
               f"{'unchanged' if unchanged else 'CHANGED'}",
               (code, valid, invalid, unchanged) == (0, 160, 0, True),
               console + f"\nInput SHA-256: {before}\n")

        observed, console, passed = [], "", True
        for label, path, phrase in (
                ("empty", FIXTURES / "synthetic-empty.csv", "is empty"),
                ("missing", FIXTURES / "does-not-exist.csv", "not found")):
            code, text, rows = run(path, base / label)
            ok = code == 1 and phrase in text and not rows
            passed = passed and ok
            observed.append(f"{label}: exit {code}, "
                            f"'{phrase}' {'logged' if phrase in text else 'absent'}, "
                            f"{len(rows)} output files")
            console += text
        record("T02", "Empty or missing input",
               "synthetic-empty.csv and a nonexistent path",
               "exit 1; clear error; no output files, for both",
               " | ".join(observed), passed, console)

        code, console, rows = run(
            FIXTURES / "synthetic-constraint-violation.csv", base / "t03")
        bad = rows.get("invalid-records", [])
        reason = bad[0]["reason"] if bad else "none"
        valid = len(rows.get("parsed-invoices", []))
        record("T03", "Constraint violation (non-ISO date, synthetic)",
               "tests/fixtures/synthetic-constraint-violation.csv",
               "exit 0; 0 valid; 1 invalid; reason names ISO date",
               f"exit {code}; {valid} valid; {len(bad)} invalid; {reason}",
               code == 0 and valid == 0 and len(bad) == 1 and "ISO" in reason,
               console)

    with (ROOT / "tests" / "validation-results.csv").open(
            "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["test_id", "test_case", "input", "expected_result",
                         "observed_result", "status", "evidence"])
        writer.writerows(results)
    for row in results:
        print(row[0], row[5], "-", row[4])
    return 0 if all(row[5] == "PASS" for row in results) else 1


if __name__ == "__main__":
    sys.exit(main())
