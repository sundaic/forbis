"""CSV export for finance. Mounted by `router.py`, which sets the prefix and tag."""

import csv
import io
from datetime import datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.orm import InstrumentedAttribute, Session

from app.core.audit import audit
from app.core.auth import Finance
from app.core.db import write_session
from app.core.deps import ClientIp, Db, EngineDep
from app.core.schemas import Period
from app.core.time import WIB
from app.models import LedgerEntry, Order, Payout

router = APIRouter()
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r", "\n")


def _cell(value: Any) -> Any:
    """Keeps spreadsheets from executing user-controlled text."""
    if isinstance(value, str) and value.startswith(FORMULA_PREFIXES):
        return f"'{value}"
    return value


def _export_rows(
    session: Session, dataset: str, period: Period
) -> tuple[list[str], list[list[Any]]]:
    model: type[LedgerEntry] | type[Payout] | type[Order]
    created: InstrumentedAttribute[datetime]
    if dataset == "ledger":
        model, created = LedgerEntry, LedgerEntry.created_at
        columns = [
            "id",
            "created_at",
            "account",
            "amount",
            "business_id",
            "order_id",
            "event_key",
            "note",
        ]
    elif dataset == "payouts":
        model, created = Payout, Payout.created_at
        columns = [
            "id",
            "created_at",
            "business_id",
            "amount",
            "bank_fee",
            "status",
            "bank_name",
            "bank_account",
            "bank_holder",
            "failure_reason",
        ]
    else:
        # No recipient, address or note: finance does not need them.
        model, created = Order, Order.created_at
        columns = [
            "id",
            "created_at",
            "status",
            "buyer_id",
            "business_id",
            "subtotal",
            "shipping_cost",
            "infaq_amount",
        ]
    # shortcut: the whole period is built in memory; stream once exports reach ~100k rows.
    records = session.scalars(period.apply(select(model), created).order_by(model.id))
    rows = []
    for record in records:
        extra = record.bank_snapshot if isinstance(record, Payout) else {}
        values = [extra[name] if name in extra else getattr(record, name) for name in columns]
        values[1] = getattr(record, "created_at").astimezone(WIB).isoformat()  # noqa: B009
        rows.append([_cell(value) for value in values])
    return columns, rows


@router.get("/admin/export", response_class=Response)
def export_data(
    dataset: Literal["ledger", "payouts", "orders"],
    admin: Finance,
    engine: EngineDep,
    session: Db,
    period: Annotated[Period, Depends()],
    ip: ClientIp,
) -> Response:
    columns, rows = _export_rows(session, dataset, period)
    with write_session(engine) as writer:
        audit(
            writer,
            admin.user_id,
            "export",
            dataset,
            {"from": str(period.start), "to": str(period.end), "rows": len(rows)},
            ip,
        )
    output = io.StringIO()
    csv_writer = csv.writer(output)
    csv_writer.writerow(columns)
    csv_writer.writerows(rows)
    return Response(
        output.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="forbis-{dataset}.csv"'},
    )
