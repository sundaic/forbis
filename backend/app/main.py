import json
import logging
import re
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from time import perf_counter
from uuid import uuid4

from fastapi import Depends, FastAPI, Request, Response
from fastapi.routing import APIRoute
from fastapi.staticfiles import StaticFiles

from app import files_router, system
from app.auth.router import router as auth_router
from app.business.admin_router import router as admin_router
from app.business.router import router as business_router
from app.catalog.router import router as catalog_router
from app.core.config import Settings, get_settings
from app.core.db import make_engine
from app.core.errors import error_response, register_error_handlers
from app.core.gates import MinuteCounter, gate
from app.ledger.router import router as ledger_router
from app.order.router import router as order_router
from app.payment.router import router as payment_router
from app.payment.router import webhook_router
from app.support.router import router as support_router

REQUEST_ID = re.compile(r"[A-Za-z0-9-]{1,64}")

log = logging.getLogger("forbis")


def setup_logging() -> None:
    if log.handlers:
        return
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    log.addHandler(handler)
    log.setLevel(logging.INFO)


def operation_id(route: APIRoute) -> str:
    """Stable ids (tag_function) so generated TypeScript and Dart clients do not churn."""
    return f"{route.tags[0] if route.tags else 'app'}_{route.name}"


async def request_context(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    incoming = request.headers.get("x-request-id", "")
    request_id = incoming if REQUEST_ID.fullmatch(incoming) else uuid4().hex
    started = perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        log.exception("unhandled error, request_id=%s", request_id)
        response = error_response(500, "INTERNAL_ERROR", "Terjadi kesalahan di server")
    response.headers["X-Request-ID"] = request_id
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Cache-Control", "no-store")
    log.info(
        json.dumps(
            {
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": round((perf_counter() - started) * 1000, 1),
            }
        )
    )
    return response


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    setup_logging()
    engine = make_engine(settings.database_url)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        engine.dispose()

    public_docs = settings.env != "production"
    app = FastAPI(
        title="Forbis API",
        version="0.1.0",
        lifespan=lifespan,
        generate_unique_id_function=operation_id,
        openapi_url="/openapi.json" if public_docs else None,
        docs_url="/docs" if public_docs else None,
        redoc_url=None,
        dependencies=[Depends(gate)],
    )
    app.state.engine = engine
    app.state.settings = settings
    app.state.minute_counter = MinuteCounter()
    app.middleware("http")(request_context)
    register_error_handlers(app)
    for router in (
        system.router,
        auth_router,
        files_router.router,
        business_router,
        admin_router,
        catalog_router,
        order_router,
        payment_router,
        webhook_router,
        ledger_router,
        support_router,
    ):
        app.include_router(router)
    # Production serves /media from Caddy; this is only for local development.
    if settings.env == "local":
        app.mount("/media", StaticFiles(directory=settings.media_dir, check_dir=False))
    return app
