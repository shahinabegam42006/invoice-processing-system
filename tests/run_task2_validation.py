"""Run the Task 2 cases T01-T03 and save real evidence.

Usage: python tests/run_task2_validation.py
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
EVIDENCE = ROOT / "evidence" / "task2"


def run(input_path, work):
    """Run the validator; return exit code, console text and outputs."""
    done = subprocess.run(
        [sys.executable, str(ROOT / "src" / "invoice_validator.py"),
         "--input", str(input_path), "--output-dir", str(work / "out"),
         "--log", str(work / "run.log")],
        capture_output=True, text=True)
    outputs = {}
    for path in (work / "out").glob("*.csv"):
        with path.open(encoding="utf-8", newline="") as handle:
            outputs[path.stem] = list(csv.DictReader(handle))
    return done.returncode, done.stderr, outputs


def counts(outputs):
    """Return valid count, invalid count and grand total from the summary."""
    s = {r["metric"]: r["value"] for r in outputs.get("validation-summary", [])}
    return (s.get("valid_records"), s.get("invalid_records"),
            s.get("sum_invoice_total"))


def digest():
    return hashlib.sha256(DATA.read_bytes()).hexdigest()


def main():
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    results = []

    def record(case, name, expected, observed, passed, console):
        (EVIDENCE / f"{case}.txt").write_text(
            f"{case}: {name}\nExpected: {expected}\nObserved: {observed}\n"
            f"Result: {'PASS' if passed else 'FAIL'}\n\n"
            f"Console output:\n{console}", encoding="utf-8")
        results.append([case, name, expected, observed,
                        "PASS" if passed else "FAIL",
                        f"evidence/task2/{case}.txt"])

    with tempfile.TemporaryDirectory() as folder:
        base = Path(folder)

        before = digest()
        code, console, out = run(DATA, base / "t01")
        after = digest()
        valid, invalid, total = counts(out)
        record("T01", "Normal input",
               "exit 0; 160 valid; 0 invalid; grand total 284412.56; "
               "input unchanged",
               f"exit {code}; {valid} valid; {invalid} invalid; grand total "
               f"{total}; input {'unchanged' if before == after else 'CHANGED'}",
               (code, valid, invalid, total) == (0, "160", "0", "284412.56")
               and before == after,
               console + f"\nInput SHA-256 before: {before}\n"
                         f"Input SHA-256 after:  {after}\n")

        observed, console, passed = [], "", True
        for label, path, phrase in (
                ("empty", FIXTURES / "synthetic-empty.csv", "is empty"),
                ("missing", FIXTURES / "does-not-exist.csv", "not found")):
            code, text, out = run(path, base / label)
            passed &= code == 1 and phrase in text and not out \
                and "Traceback" not in text
            observed.append(
                f"{label}: exit {code}, '{phrase}' "
                f"{'logged' if phrase in text else 'absent'}, "
                f"{len(out)} output files")
            console += text
        record("T02", "Missing or empty input",
               "both: exit 1; clear error; no output files; no crash",
               " | ".join(observed), passed, console)

        code, console, out = run(
            FIXTURES / "synthetic-task2-constraints.csv", base / "t03")
        valid, invalid, total = counts(out)
        bad = out.get("validation-invalid-records", [])
        reasons = " / ".join(f"line {r['row_number']}: {r['reason']}"
                             for r in bad)
        record("T03", "Constraint violation",
               "synthetic data: exit 0; 1 valid; 4 invalid with reasons "
               "(quantity 0 and negative, multiple errors, duplicate); "
               "grand total 22.01",
               f"exit {code}; {valid} valid; {invalid} invalid; grand total "
               f"{total}; {reasons}",
               (code, valid, invalid, total) == (0, "1", "4", "22.01")
               and all("quantity: must be greater than 0" in r["reason"]
                       for r in bad[:3])
               and "duplicate" in bad[3]["reason"],
               console)

    with (ROOT / "tests" / "task2-validation-results.csv").open(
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
