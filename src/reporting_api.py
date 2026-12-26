"""Read-only reporting API for the Invoice Processing System (Task 3).

Reuses the Task 1 parser and the Task 2 calculations. It writes no invoice
data; the only file it writes is its own log.

Run from the project folder:
    python -m uvicorn reporting_api:app --app-dir src
"""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from decimal import Decimal, localcontext
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from invoice_parser import ROOT, InputError, parse_file
from invoice_validator import TOTAL_FIELDS, compute_totals

logger = logging.getLogger("reporting_api")


class UnknownCustomer(Exception):
    """No valid invoice exists for the requested customer code."""


class UnexpectedQuery(Exception):
    """The request has query parameters, but no endpoint accepts any."""


def data_path() -> Path:
    """Invoice CSV to report on; INVOICE_DATA_FILE overrides the default."""
    return Path(os.environ.get("INVOICE_DATA_FILE")
                or ROOT / "data" / "practice-data.csv")


def add_up(totals: list[dict[str, Decimal]]) -> dict[str, str]:
    """Sum per-invoice amounts exactly and format them with 2 decimals."""
    with localcontext() as context:
        context.prec = 100
        return {name: f"{sum((t[name] for t in totals), Decimal('0.00')):f}"
                for name in TOTAL_FIELDS}


def load_report() -> dict:
    """Read the data afresh and group valid invoices by customer."""
    path = data_path()
    result = parse_file(path)
    everything: list[dict[str, Decimal]] = []
    grouped: dict[str, list[dict[str, Decimal]]] = {}
    for invoice in result.invoices:
        totals = compute_totals(invoice)
        everything.append(totals)
        grouped.setdefault(invoice.customer_code, []).append(totals)
    return {
        "meta": {"source": path.name,
                 "total_records": result.total,
                 "valid_records": len(result.invoices),
                 "invalid_records": len(result.invalid_rows)},
        "summary": {"customer_count": len(grouped), **add_up(everything)},
        "customers": {code: {"customer_code": code,
                             "invoice_count": len(items), **add_up(items)}
                      for code, items in sorted(grouped.items())},
    }


def success(data, meta: dict | None = None) -> dict:
    body = {"status": "success", "data": data}
    if meta is not None:
        body["meta"] = meta
    return body


def failure(status: int, code: str, message: str,
            headers: dict | None = None) -> JSONResponse:
    return JSONResponse(
        {"status": "error", "error": {"code": code, "message": message}},
        status_code=status, headers=headers)


def reject_query(request: Request) -> None:
    if request.query_params:
        raise UnexpectedQuery


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Open logs/api.log (or INVOICE_API_LOG) while the server runs."""
    log_path = Path(os.environ.get("INVOICE_API_LOG")
                    or ROOT / "logs" / "api.log")
    log_path.parent.mkdir(parents=True, exist_ok=True)
    handler = logging.FileHandler(log_path, encoding="utf-8")
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    try:
        yield
    finally:
        logger.removeHandler(handler)
        handler.close()


app = FastAPI(
    title="Invoice Reporting API",
    description="Customer summaries from synthetic practice invoice data.",
    version="1.0.0", lifespan=lifespan, redoc_url=None,
    redirect_slashes=False)
router = APIRouter(prefix="/api/v1", dependencies=[Depends(reject_query)])


@app.get("/health")
def health() -> dict:
    """The server is running (does not check the data file)."""
    return success({"service": "running"})


@router.get("/summary")
def summary() -> dict:
    """Overall totals for all valid invoices."""
    report = load_report()
    return success(report["summary"], report["meta"])


@router.get("/customers")
def customers() -> dict:
    """Summary for every customer."""
    report = load_report()
    return success(list(report["customers"].values()), report["meta"])


@router.get("/customers/{customer_code}")
def customer(customer_code: str) -> dict:
    """Summary for one customer; the code is matched exactly."""
    report = load_report()
    if customer_code not in report["customers"]:
        raise UnknownCustomer
    return success(report["customers"][customer_code], report["meta"])


app.include_router(router)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    response = await call_next(request)
    # %r keeps control characters in a URL from forging log lines.
    logger.info("%s %r -> %d", request.method, request.url.path,
                response.status_code)
    return response


@app.exception_handler(InputError)
def data_unavailable(_: Request, exc: InputError) -> JSONResponse:
    logger.error("Data unavailable: %s", exc)
    return failure(503, "data_unavailable",
                   "Invoice data is missing, empty or unreadable. "
                   "See the server log.")


@app.exception_handler(UnknownCustomer)
def unknown_customer(_: Request, __: UnknownCustomer) -> JSONResponse:
    return failure(404, "customer_not_found",
                   "No valid invoices found for this customer code.")


@app.exception_handler(UnexpectedQuery)
def unexpected_query(_: Request, __: UnexpectedQuery) -> JSONResponse:
    return failure(400, "invalid_request",
                   "This endpoint accepts no query parameters.")


@app.exception_handler(HTTPException)
def http_error(_: Request, exc: HTTPException) -> JSONResponse:
    codes = {404: "not_found", 405: "method_not_allowed"}
    return failure(exc.status_code, codes.get(exc.status_code, "http_error"),
                   str(exc.detail), exc.headers)
