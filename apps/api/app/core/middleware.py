"""HTTP middleware.

* ``RequestIDMiddleware`` — assigns a request id and exposes the response
  time without keeping unbounded per-request state.
* ``CORSMiddleware`` — restricts browser access to the configured
  frontend origins (never a wildcard in production).
"""
import time
from collections.abc import Callable

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        started = time.monotonic()
        request.state.request_id = (
            f"{request.client.host if request.client else 'unknown'}:{started:.6f}"
        )

        response = await call_next(request)

        response.headers["X-Request-Id"] = request.state.request_id
        response.headers["X-Response-Time-ms"] = str(
            int((time.monotonic() - started) * 1000)
        )
        return response


def add_middleware(app: FastAPI) -> None:
    # CORS first: the request-id middleware should wrap it so every
    # response (including preflight) carries the request id.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=[
            "Content-Type",
            "Authorization",
            "X-Request-Id",
            "X-CSRF-Token",
        ],
        expose_headers=["X-Request-Id", "X-Response-Time-ms"],
        max_age=600,
    )
    app.add_middleware(RequestIDMiddleware)
