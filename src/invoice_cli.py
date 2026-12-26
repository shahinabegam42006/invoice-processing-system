"""Command-line interface for the Invoice Processing System (Task 4).

Every command reuses the Task 1-3 modules. Relative paths are resolved from
the folder you run the command in, so the installed tool works anywhere.

Exit codes: 0 success, 1 input/output problem or unknown customer, 2 bad usage.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import invoice_parser
import invoice_validator

EXAMPLES = """examples:
  invoice-tool parse --input data/practice-data.csv
  invoice-tool validate --input data/practice-data.csv --output-dir output
  invoice-tool report --input data/practice-data.csv --customer "Customer Code 1"
  invoice-tool serve --input data/practice-data.csv --port 8000
"""


def port_number(text: str) -> int:
    """argparse type: a TCP port from 1 to 65535."""
    if not text.isdecimal() or not 1 <= int(text) <= 65535:
        raise argparse.ArgumentTypeError("port must be from 1 to 65535")
    return int(text)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="invoice-tool", description="Invoice Processing System.",
        epilog=EXAMPLES, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    def add(name: str, text: str) -> argparse.ArgumentParser:
        sub = commands.add_parser(name, help=text, description=text)
        sub.add_argument("--input", type=Path, required=True,
                         help="invoice CSV file")
        return sub

    for name, text, log in (
            ("parse", "Split rows into parsed and rejected files.",
             "parser.log"),
            ("validate", "Validate rows and calculate totals.",
             "validation.log")):
        sub = add(name, text)
        sub.add_argument("--output-dir", type=Path, default=Path("output"))
        sub.add_argument("--log", type=Path, default=Path("logs") / log)

    sub = add("report", "Print the customer report as JSON.")
    sub.add_argument("--customer", help="exact, case-sensitive customer code")

    sub = add("serve", "Start the reporting API on this computer only.")
    sub.add_argument("--port", type=port_number, default=8000)
    sub.add_argument("--log", type=Path, default=Path("logs") / "api.log")
    return parser


def run_files(args: argparse.Namespace) -> int:
    """Hand parse/validate over to the Task 1 or Task 2 entry point."""
    module = invoice_parser if args.command == "parse" else invoice_validator
    try:
        return module.main(["--input", str(args.input),
                            "--output-dir", str(args.output_dir),
                            "--log", str(args.log)])
    finally:
        # Windows cannot delete a log file that is still open.
        for handler in list(invoice_parser.logger.handlers):
            handler.close()
            invoice_parser.logger.removeHandler(handler)


def report(args: argparse.Namespace) -> int:
    """Print the same figures the API returns, without starting a server."""
    import reporting_api  # imported late: parse/validate do not need FastAPI

    previous = os.environ.get("INVOICE_DATA_FILE")
    os.environ["INVOICE_DATA_FILE"] = str(args.input)
    try:
        result = reporting_api.load_report()
    except invoice_parser.InputError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    finally:
        if previous is None:
            del os.environ["INVOICE_DATA_FILE"]
        else:
            os.environ["INVOICE_DATA_FILE"] = previous

    if args.customer is None:
        data = {"summary": result["summary"],
                "customers": list(result["customers"].values())}
    elif args.customer in result["customers"]:
        data = result["customers"][args.customer]
    else:
        print("ERROR: no valid invoices for this customer code",
              file=sys.stderr)
        return 1
    print(json.dumps({"data": data, "meta": result["meta"]}, indent=2))
    return 0


def serve(args: argparse.Namespace) -> int:
    """Run the Task 3 API with Uvicorn until Ctrl+C."""
    if not args.input.is_file():
        print(f"ERROR: input file not found: {args.input.name}",
              file=sys.stderr)
        return 1
    if args.input.resolve() == args.log.resolve():
        print("ERROR: the log path would overwrite the input file",
              file=sys.stderr)
        return 1

    import uvicorn

    os.environ["INVOICE_DATA_FILE"] = str(args.input.resolve())
    os.environ["INVOICE_API_LOG"] = str(args.log.resolve())
    uvicorn.run("reporting_api:app", host="127.0.0.1", port=args.port)
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    handlers = {"parse": run_files, "validate": run_files,
                "report": report, "serve": serve}
    return handlers[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
