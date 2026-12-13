"""Pure ASGI request-body limit for multipart project uploads.

Starlette's multipart parser buffers each part and only enforces the file
limit after it has consumed the request.  A generic proxy can therefore let a
multi-gigabyte body through before the application ever sees a 413.  This
middleware sits in front of routing and enforces a hard cap on the complete
request body while it is still arriving.

It intentionally does not rely on ``Content-Length``: the byte counter wraps
``receive`` and aborts as soon as the cap is crossed.  A missing, invalid or
lying ``Content-Length`` cannot bypass the cap.  When ``Content-Length`` is
present and exceeds the cap we reject immediately without reading the body.
"""

from __future__ import annotations

import json
from typing import Awaitable, Callable

from starlette.datastructures import Headers
from starlette.middleware.body_limit import MAX_BODY_SIZE_SCOPE_KEY, _RequestBodyTooLarge

from app.core.config import settings

_METHODS = {"POST"}
_PATH_PREFIXES = ("/api/projects/me/",)


class _BodyTooLarge(_RequestBodyTooLarge):
    def __init__(self, max_bytes: int) -> None:
        super().__init__()
        self.detail = f"Request body exceeds the maximum size of {max_bytes} bytes."


async def _send_json(send, status: int, detail: str) -> None:
    body = json.dumps({"detail": detail}).encode("utf-8")
    await send(
        {
            "type": "http.response.start",
            "status": status,
            "headers": [
                (b"content-type", b"application/json; charset=utf-8"),
                (b"content-length", str(len(body)).encode("ascii")),
                (b"cache-control", b"no-store"),
            ],
        }
    )
    await send({"type": "http.response.body", "body": body})


class BodyLimitMiddleware:
    def __init__(self, app) -> None:
        self.app = app

    async def __call__(
        self,
        scope,
        receive: Callable[[], Awaitable[dict]],
        send,
    ) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        method = scope.get("method", "").upper()
        if method not in _METHODS or not path.startswith(_PATH_PREFIXES):
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)
        content_lengths = [
            value for key, value in headers.raw if key.lower() == b"content-length"
        ]
        transfer_encodings = [
            value for key, value in headers.raw if key.lower() == b"transfer-encoding"
        ]

        if len(content_lengths) > 1:
            await _send_json(send, 400, "Conflicting Content-Length headers.")
            return
        if content_lengths and transfer_encodings:
            await _send_json(
                send, 400, "Content-Length and Transfer-Encoding cannot both be set."
            )
            return

        max_bytes = int(settings.asset_request_max_bytes or 0)
        if max_bytes <= 0:
            # A misconfigured limit should fail closed, not become unlimited.
            await _send_json(send, 500, "Request body limit is not configured.")
            return
        # Tell FastAPI that any body-limit exception raised while parsing
        # must not be turned into a generic 400 by the route handler.
        scope[MAX_BODY_SIZE_SCOPE_KEY] = max_bytes

        if content_lengths:
            raw_length = content_lengths[0]
            try:
                declared = int(raw_length.decode("ascii"))
            except (ValueError, UnicodeDecodeError):
                await _send_json(send, 400, "Invalid Content-Length header.")
                return
            if declared < 0:
                await _send_json(send, 400, "Invalid Content-Length header.")
                return
            if declared > max_bytes:
                await _send_json(
                    send,
                    413,
                    f"Request body exceeds the maximum size of {max_bytes} bytes.",
                )
                return

        received = 0
        response_started = False

        async def wrapped_receive() -> dict:
            nonlocal received
            message = await receive()
            if message.get("type") == "http.request":
                received += len(message.get("body", b""))
                if received > max_bytes:
                    raise _BodyTooLarge(max_bytes)
            return message

        async def wrapped_send(message: dict) -> None:
            nonlocal response_started
            if message.get("type") == "http.response.start":
                response_started = True
            await send(message)

        try:
            await self.app(scope, wrapped_receive, wrapped_send)
        except _BodyTooLarge:
            if response_started:
                # The response has already begun; the server should close the
                # connection rather than let a truncated success look valid.
                await send({"type": "http.response.disconnect"})
            else:
                await _send_json(
                    send,
                    413,
                    f"Request body exceeds the maximum size of {max_bytes} bytes.",
                )