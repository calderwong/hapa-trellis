from __future__ import annotations

import secrets
import time

from fastapi import HTTPException, Request, Response

from .config import Settings

LIFETIME = 900
MAX_SESSIONS = 64
INTENT = "trellis-dashboard"


def require_browser(request: Request, settings: Settings) -> None:
    """Only accept a direct request to this exact literal loopback listener."""
    host = settings.host
    port = settings.port
    authority = f"[{host}]" if host == "::1" else host
    if port != 80:
        authority += f":{port}"
    origin = request.headers.getlist("origin")
    if (
        host not in {"127.0.0.1", "::1"}
        or getattr(request.app.state, "listener", None) != (host, port)
        or request.scope.get("scheme") != "http"
        or tuple(request.scope.get("server") or ()) != (host, port)
        or not request.client or request.client.host != host
        or request.headers.getlist("host") != [authority]
        or request.headers.getlist("sec-fetch-site") != ["same-origin"]
        or request.headers.getlist("x-hapa-intent") != [INTENT]
        or ((request.method != "GET" or origin) and origin != [f"http://{authority}"])
        or any(k == "forwarded" or k.startswith("x-forwarded-") for k in request.headers)
    ):
        raise HTTPException(403, "First-party loopback request required")


class BrowserSessions:
    """Per-process, opaque, absolute expiry. No bearer material is used."""

    def __init__(self, port: int):
        self.cookie = f"hapa_trellis_{port}"
        self.expires: dict[str, float] = {}

    def current(self, request: Request) -> str | None:
        key = request.cookies.get(self.cookie)
        if key and self.expires.get(key, 0) > time.monotonic():
            return key
        return None

    def issue(self, request: Request, response: Response) -> None:
        now = time.monotonic()
        self.expires = {k: v for k, v in self.expires.items() if v > now}
        key = self.current(request)
        if key is None:
            if len(self.expires) >= MAX_SESSIONS:
                raise HTTPException(429, "Session limit reached")
            key = secrets.token_urlsafe(32)
            self.expires[key] = now + LIFETIME
        response.set_cookie(
            self.cookie, key, max_age=max(1, int(self.expires[key] - now)),
            httponly=True, samesite="strict", path="/",
        )
        response.headers["Cache-Control"] = "no-store"


def authorize(request: Request, settings: Settings) -> None:
    headers = request.headers.getlist("authorization")
    if headers:
        if len(headers) != 1 or not headers[0].startswith("Bearer "):
            raise HTTPException(401, "Bearer authorization required")
        token = headers[0][7:].strip()
        if not token or not secrets.compare_digest(token.encode(), settings.token.encode()):
            raise HTTPException(403, "Invalid authorization")
        return
    if "x-hapa-intent" not in request.headers and not request.cookies:
        raise HTTPException(401, "Authentication required")
    require_browser(request, settings)
    if not request.app.state.sessions.current(request):
        raise HTTPException(401, {"code": "session_required", "phase": "pre_dispatch"})
