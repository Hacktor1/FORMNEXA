import time
from collections.abc import Callable
from fastapi import FastAPI, Request
from starlette.middleware.base import BaseHTTPMiddleware

_REQUEST_START: dict[str, float] = {}


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        rid = f"{request.client.host if request.client else 'unknown'}:{time.monotonic():.4f}"
        request.state.request_id = rid
        _REQUEST_START[rid] = time.monotonic()
        response = await call_next(request)
        response.headers["X-Request-Id"] = rid
        response.headers["X-Response-Time-ms"] = str(
            int((time.monotonic() - _REQUEST_START[rid]) * 1000)
        )
        return response


def add_middleware(app: FastAPI) -> None:
    app.add_middleware(RequestIDMiddleware)
