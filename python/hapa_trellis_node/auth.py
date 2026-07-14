from __future__ import annotations

from fastapi import HTTPException, Request, status

from .config import Settings


class BearerAuth:
    def __init__(self, settings: Settings):
        self.settings = settings

    async def __call__(self, request: Request) -> None:
        header = request.headers.get("authorization", "")
        prefix = "Bearer "
        if not header.startswith(prefix):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="missing bearer token")
        token = header[len(prefix) :].strip()
        if not token or token != self.settings.token:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="invalid bearer token")
