"""Operator-adjustable settings. Legal numbers live in core/constants.py instead."""

from typing import Any

from sqlalchemy.orm import Session

from app.models import AppSetting

DEFAULTS: dict[str, Any] = {
    "order_deadline_hours": {"diajukan": 72, "ditawarkan": 48, "menunggu_bayar": 24},
    "qris_fee_estimate_bps": 70,
    "payout_bank_fee_estimate": 2500,
    "min_order_amount": 1000,
    "max_order_amount": 5_000_000,
    "max_open_orders_per_buyer": 10,
    "payments_enabled": True,
    "maintenance_mode": False,
    "min_app_version": "",
    "holidays": [],
}


def get(session: Session, key: str) -> Any:
    row = session.get(AppSetting, key)
    return DEFAULTS[key] if row is None else row.value


def put(session: Session, key: str, value: Any, user_id: int | None) -> None:
    row = session.get(AppSetting, key)
    if row is None:
        session.add(AppSetting(key=key, value=value, updated_by=user_id))
    else:
        row.value, row.updated_by = value, user_id
