"""Checks applied to every request: general rate limit, maintenance mode, minimum app version."""

from threading import Lock
from time import time
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.core import app_settings
from app.core.auth import load_session
from app.core.crypto import sha256_hex
from app.core.deps import client_ip, get_engine
from app.core.errors import AppError

ANONYMOUS_PER_MINUTE = 300
SIGNED_IN_PER_MINUTE = 100
EXEMPT = ("/healthz", "/readyz", "/webhooks/")
OPEN_IN_MAINTENANCE = (
    "/api/v1/auth/",
    "/api/v1/admin/",
    "/api/v1/public/",
    "/api/v1/legal/",
    "/api/v1/infaq",
)
READABLE_IN_MAINTENANCE = ("/api/v1/categories", "/api/v1/products", "/api/v1/businesses")


class MinuteCounter:
    # shortcut: per process, so N workers allow N times the limit. Sensitive limits (OTP,
    # uploads, quotas) use the database instead; move this to Redis with a second server.
    def __init__(self) -> None:
        self.window = 0
        self.counts: dict[str, int] = {}
        self.lock = Lock()

    def add(self, key: str) -> tuple[int, int]:
        now = int(time())
        with self.lock:
            if now // 60 != self.window:
                self.window, self.counts = now // 60, {}
            self.counts[key] = self.counts.get(key, 0) + 1
            return self.counts[key], 60 - now % 60


def _version(value: str) -> tuple[int, ...]:
    parts = value.split(".")
    return tuple(int(part) for part in parts if part.isdigit()) if parts else ()


def _limit(counter: MinuteCounter, key: str, limit: int) -> None:
    count, retry_after = counter.add(key)
    if count > limit:
        raise AppError(
            429,
            "RATE_LIMITED",
            "Terlalu banyak permintaan",
            {"retry_after_seconds": retry_after},
            {"Retry-After": str(retry_after)},
        )


def _is_admin(engine: Engine, header: str) -> bool:
    scheme, _, value = header.partition(" ")
    if scheme.lower() != "bearer":
        return False
    loaded = load_session(engine, value)
    return loaded is not None and loaded[0].is_admin


def gate(request: Request, engine: Annotated[Engine, Depends(get_engine)]) -> None:
    path = request.url.path
    if path.startswith(EXEMPT):
        return

    token = request.headers.get("authorization", "")
    counter: MinuteCounter = request.app.state.minute_counter
    # The address limit applies to every request: an invented token cannot reset it.
    _limit(counter, client_ip(request), ANONYMOUS_PER_MINUTE)
    if token:
        _limit(counter, sha256_hex(token.encode()), SIGNED_IN_PER_MINUTE)

    if not path.startswith("/api/v1/"):
        return
    with Session(engine) as session:
        maintenance = app_settings.get(session, "maintenance_mode")
        minimum = app_settings.get(session, "min_app_version")
    if maintenance and not (
        path.startswith(OPEN_IN_MAINTENANCE)
        or (request.method == "GET" and path.startswith(READABLE_IN_MAINTENANCE))
        or _is_admin(engine, token)
    ):
        raise AppError(503, "MAINTENANCE", "Sedang pemeliharaan, coba lagi nanti")
    if (
        minimum
        and token
        and request.headers.get("x-client") == "android"
        and _version(request.headers.get("x-app-version", "")) < _version(minimum)
    ):
        raise AppError(426, "UPGRADE_REQUIRED", "Perbarui aplikasi untuk melanjutkan")
