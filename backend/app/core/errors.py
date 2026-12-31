from collections.abc import Mapping
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from starlette.exceptions import HTTPException

HTTP_CODES = {
    401: "UNAUTHENTICATED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    413: "FILE_TOO_LARGE",
    429: "RATE_LIMITED",
}


class AppError(Exception):
    def __init__(
        self,
        status: int,
        code: str,
        message: str,
        details: Any = None,
        headers: Mapping[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.details = details
        self.headers = headers


def not_found(message: str = "Data tidak ditemukan") -> AppError:
    return AppError(404, "NOT_FOUND", message)


def forbidden(message: str = "Anda tidak berhak melakukan ini") -> AppError:
    return AppError(403, "FORBIDDEN", message)


def conflict(message: str, code: str = "CONFLICT") -> AppError:
    return AppError(409, code, message)


def invalid(field: str, message: str) -> AppError:
    return AppError(422, "VALIDATION_ERROR", "Data tidak valid", {field: [message]})


def error_response(
    status: int,
    code: str,
    message: str,
    details: Any = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    body = {"error": {"code": code, "message": message, "details": details}}
    return JSONResponse(body, status_code=status, headers=headers)


# Forms show these next to the field, so the common Pydantic errors need Indonesian.
VALIDATION_MESSAGES = {
    "missing": "Wajib diisi",
    "string_too_short": "Minimal {min_length} karakter",
    "string_too_long": "Maksimal {max_length} karakter",
    "string_pattern_mismatch": "Format tidak sesuai",
    "int_parsing": "Harus berupa angka",
    "int_type": "Harus berupa angka",
    "greater_than": "Harus lebih dari {gt}",
    "greater_than_equal": "Minimal {ge}",
    "less_than": "Harus kurang dari {lt}",
    "less_than_equal": "Maksimal {le}",
    "too_short": "Minimal {min_length} pilihan",
    "too_long": "Maksimal {max_length} pilihan",
    "enum": "Pilihan tidak dikenal",
    "literal_error": "Pilihan tidak dikenal",
    "date_from_datetime_parsing": "Tanggal tidak valid",
    "date_parsing": "Tanggal tidak valid",
    "bool_parsing": "Pilihan tidak dikenal",
    "extra_forbidden": "Isian ini tidak dikenal",
}


def validation_message(error: Mapping[str, Any]) -> str:
    if error["type"] == "value_error":
        # Our own validators already write Indonesian; Pydantic adds an English prefix.
        return str(error["msg"]).removeprefix("Value error, ")
    template = VALIDATION_MESSAGES.get(error["type"], "Isian tidak valid")
    return template.format(**error.get("ctx", {}))


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error(_: Request, exc: AppError) -> JSONResponse:
        return error_response(exc.status, exc.code, exc.message, exc.details, exc.headers)

    @app.exception_handler(HTTPException)
    async def http_error(_: Request, exc: HTTPException) -> JSONResponse:
        code = HTTP_CODES.get(exc.status_code, "HTTP_ERROR")
        return error_response(exc.status_code, code, str(exc.detail), headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        # Submitted values are never echoed back.
        details: dict[str, list[str]] = {}
        for error in exc.errors():
            location = error["loc"]
            field = ".".join(str(part) for part in location[1:]) or str(location[0])
            details.setdefault(field, []).append(validation_message(error))
        return error_response(422, "VALIDATION_ERROR", "Data tidak valid", details)

    @app.exception_handler(OperationalError)
    async def database_error(_: Request, exc: OperationalError) -> JSONResponse:
        if "database is locked" not in str(exc.orig):
            raise exc
        return error_response(
            503, "SERVICE_BUSY", "Server sedang sibuk, coba lagi", headers={"Retry-After": "1"}
        )
