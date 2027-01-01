"""Single-worker read budgets and response policy. No request body buffering."""
import logging
from collections import Counter
from threading import Lock

from starlette.datastructures import MutableHeaders
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.config import settings
from app.services.rate_limit import rate_limiter

logger = logging.getLogger(__name__)
PUBLIC = {"models", "assets", "creators", "projects", "categories", "licenses"}


class PublicTraffic:
    def __init__(self, app: ASGIApp):
        self.app = app
        self.active: Counter[str] = Counter()
        self.lock = Lock()

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        path = scope["path"]

        async def respond(message: Message):
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["X-Content-Type-Options"] = "nosniff"
                headers["X-Frame-Options"] = "DENY"
                headers["Referrer-Policy"] = "no-referrer"
                headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
                headers.setdefault("Content-Security-Policy", "frame-ancestors 'none'; base-uri 'none'; object-src 'none'")
                if path.startswith("/api/") and "no-store" not in headers.get("cache-control", "").lower():
                    headers["Cache-Control"] = "no-store, max-age=0"
            await send(message)

        parts = path.strip("/").split("/")
        if (scope["method"] not in {"GET", "HEAD"} or len(parts) < 2
                or parts[0] != "api" or parts[1] not in PUBLIC or parts[2:3] == ["me"]):
            return await self.app(scope, receive, respond)

        # Use only the ASGI peer. Never parse browser-supplied forwarding headers.
        peer = (scope.get("client") or ("unknown",))[0]
        stream = parts[-1] in {"preview", "download"}
        kind = "media" if stream else "catalog"
        budget = settings.media_per_minute if stream else settings.catalog_per_minute
        allowed, retry = rate_limiter.try_consume([(f"public:{kind}:{peer}", budget, 60)])
        if allowed and stream:
            with self.lock:
                if self.active[peer] >= settings.concurrent_media:
                    allowed, retry = False, 1
                else:
                    self.active[peer] += 1
        if not allowed:
            logger.warning("Public %s budget exceeded", kind)
            response = JSONResponse({"detail": "Too many requests"}, status_code=429,
                                    headers={"Retry-After": str(retry)})
            return await response(scope, receive, respond)
        try:
            await self.app(scope, receive, respond)
        finally:
            if stream:
                with self.lock:
                    self.active[peer] -= 1
                    if not self.active[peer]:
                        del self.active[peer]
