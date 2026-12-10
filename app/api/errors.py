"""Canonical error envelope for the HTTP API.

Every non-2xx /api/* response is ``{"error": <message>, "status": <code>}``.
Clients branch on ``error``; FastAPI's default ``{"detail": ...}`` (401/404/422)
and the ad-hoc per-route 401s are all normalised here, so a client never has to
know which router produced the failure.

Install once on the FastAPI app: ``install_error_handlers(app)``.
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


def _message(exc: Exception) -> str:
    """Best-effort human message for any exception, never empty."""
    detail = getattr(exc, "detail", None)
    if isinstance(detail, str) and detail.strip():
        return detail
    if isinstance(detail, list) and detail and isinstance(detail[0], dict):
        first = detail[0]
        loc = ".".join(str(p) for p in first.get("loc", ()) if p != "body")
        return f"invalid {loc or 'request'}: {first.get('msg', 'invalid value')}"
    if str(exc).strip():
        return str(exc)
    return f"request failed ({type(exc).__name__})"


def _error_response(exc: Exception, status_code: int) -> JSONResponse:
    return JSONResponse(
        {"error": _message(exc), "status": status_code}, status_code=status_code
    )


def install_error_handlers(app: FastAPI) -> None:
    """Route HTTPException (401/404/405/...) and validation errors through the envelope."""

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return _error_response(exc, exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def _validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return _error_response(exc, 422)