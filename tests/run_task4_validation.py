"""Build and install the package in a fresh environment, then run T01-T05.

Usage: python tests/run_task4_validation.py   (needs internet for pip)
Rewrites only evidence/task4/ and tests/task4-validation-results.csv.
"""

import csv
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import venv
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence" / "task4"
FIXTURES = ROOT / "tests" / "fixtures"


def main():
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    stamp = (f"Run: {datetime.now():%Y-%m-%d %H:%M}, "
             f"{platform.system()}, Python {platform.python_version()}")
    results = []
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        # Build from a copy so no build folders appear in the repository.
        source = temp / "source"
        shutil.copytree(ROOT, source, ignore=shutil.ignore_patterns(
            ".git", ".venv", "__pycache__", "build", "*.egg-info"))
        venv.create(temp / "env", with_pip=True)
        scripts = temp / "env" / ("Scripts" if os.name == "nt" else "bin")
        python = scripts / "python"
        tool = scripts / "invoice-tool"
        work = temp / "work"  # outside the project, like a real user
        work.mkdir()
        for name in ("practice-data.csv",):
            shutil.copy(ROOT / "data" / name, work / name)
        for path in FIXTURES.glob("synthetic-*.csv"):
            shutil.copy(path, work / path.name)

        def run(command, cwd=work):
            done = subprocess.run(
                [str(c) for c in command], cwd=cwd, capture_output=True,
                text=True, encoding="utf-8", errors="replace")
            shown = " ".join(str(c) for c in command)
            text = f"$ {shown}\n{done.stdout}{done.stderr}" \
                   f"[exit code {done.returncode}]\n"
            return done.returncode, text.replace(str(temp), "<temp>")

        def save(name, text):
            (EVIDENCE / name).write_text(f"{stamp}\n\n{text}",
                                         encoding="utf-8")

        def record(case, title, expected, observed, passed, evidence):
            results.append([case, title, expected, observed,
                            "PASS" if passed else "FAIL",
                            f"evidence/task4/{evidence}"])

        code, text = run([python, "-m", "pip", "install",
                          f"{source}[test]"])
        check, imports = run([python, "-c", (
            "import invoice_cli, invoice_parser, invoice_validator, "
            "reporting_api; print(invoice_cli.__file__)")])
        deps, pip_check = run([python, "-m", "pip", "check"])
        _, listing = run([python, "-m", "pip", "show", "-f",
                          "invoice-processing-system"])
        save("install.txt", text + imports + pip_check)
        save("package-contents.txt", listing)
        record("T04", "Clean install and imports",
               "install, imports and pip check all exit 0",
               f"exit codes {code}, {check}, {deps}",
               (code, check, deps) == (0, 0, 0), "install.txt")
        if code:
            save("cli-output.txt", "Install failed; no CLI run.\n")
        else:
            c1, t1 = run([tool, "--help"])
            c2, t2 = run([tool, "validate", "--input", "practice-data.csv"])
            c3, t3 = run([tool, "report", "--input", "practice-data.csv"])
            total = None
            if c3 == 0:
                body = t3[t3.index("{"):t3.rindex("}") + 1]
                total = json.loads(body)["data"]["summary"]["invoice_total"]
            record("T01", "Normal input",
                   "exit 0; grand total 284412.56",
                   f"exit codes {c1}, {c2}, {c3}; total {total}",
                   (c1, c2, c3, total) == (0, 0, 0, "284412.56"),
                   "cli-output.txt")
            c4, t4 = run([tool, "validate", "--input", "synthetic-empty.csv",
                          "--output-dir", "empty-out"])
            c5, t5 = run([tool, "validate", "--input", "missing.csv",
                          "--output-dir", "empty-out"])
            none_written = not (work / "empty-out").exists()
            record("T02", "Missing or empty input",
                   "both exit 1; no output files",
                   f"exit codes {c4}, {c5}; output folder "
                   f"{'absent' if none_written else 'present'}",
                   (c4, c5) == (1, 1) and none_written, "cli-output.txt")
            c6, t6 = run([tool, "report", "--input",
                          "synthetic-task4-duplicates.csv"])
            found = '"invalid_records": 1' in t6 and '"27.00"' in t6
            record("T03", "Constraint violation (duplicate invoice_id)",
                   "1 invalid record; total 27.00",
                   f"exit {c6}; expected values {'found' if found else 'not found'}",
                   c6 == 0 and found, "cli-output.txt")
            save("cli-output.txt", "".join((t1, t2, t3, t4, t5, t6)))

            with socket.socket() as probe:
                probe.bind(("127.0.0.1", 0))
                port = probe.getsockname()[1]
            server = subprocess.Popen(
                [str(tool), "serve", "--input", "practice-data.csv",
                 "--port", str(port)], cwd=work,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            reply = "no response"
            opener = urllib.request.build_opener(
                urllib.request.ProxyHandler({}))
            try:
                for _ in range(100):
                    try:
                        with opener.open(f"http://127.0.0.1:{port}"
                                         "/api/v1/summary", timeout=5) as r:
                            reply = r.read().decode()
                        break
                    except OSError:
                        time.sleep(0.1)
            finally:
                server.terminate()
                server.wait(timeout=10)
            save("api-serve.txt", f"GET /api/v1/summary\n{reply}\n")
            served = '"284412.56"' in reply
            record("T05", "Installed API server",
                   "summary returns grand total 284412.56",
                   "total returned" if served else reply[:80],
                   served, "api-serve.txt")

        # Full suite against the INSTALLED dependencies.
        suite, text = run([python, "-m", "unittest", "discover", "-s",
                           "tests", "-v"], cwd=source)
        save("test-results.txt", text)

    results.sort()
    with (ROOT / "tests" / "task4-validation-results.csv").open(
            "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["test_id", "test_case", "expected", "observed",
                         "pass_fail", "evidence"])
        writer.writerows(results)
    summary = "".join(f"{r[0]} {r[4]} - {r[3]}\n" for r in results)
    summary += f"Unit/integration suite exit code: {suite}\n"
    save("summary.txt", summary)
    print(summary)
    return 0 if suite == 0 and all(r[4] == "PASS" for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
