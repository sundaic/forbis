"""Money views for the public, sellers and buyers. Finance endpoints are in the sub-routers."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import app_settings, files
from app.core.auth import CurrentUser, Principal, business_of
from app.core.deps import Db, SettingsDep, Write
from app.core.enums import Account, BusinessStatus, PayoutStatus, RefundStatus
from app.core.errors import conflict, not_found
from app.core.schemas import Envelope, Page, PageQuery, Period, paginate
from app.ledger import admin, bookkeeping, export, payouts, schemas
from app.ledger import service as ledger
from app.models import (
    Business,
    Disbursement,
    LedgerEntry,
    Order,
    Payment,
    Payout,
    Refund,
    StoredFile,
)

router = APIRouter(prefix="/api/v1", tags=["finance"])
router.include_router(admin.router)
router.include_router(bookkeeping.router)
router.include_router(export.router)

Paging = Annotated[PageQuery, Depends()]
PeriodQuery = Annotated[Period, Depends()]
SELLER_STATES = (BusinessStatus.AKTIF, BusinessStatus.DITANGGUHKAN)


def _seller(session: Session, user: Principal) -> Business:
    return business_of(session, user.user_id, *SELLER_STATES)


@router.get("/me/balance")
def my_balance(user: CurrentUser, session: Db) -> Envelope[schemas.BalanceOut]:
    business = _seller(session, user)
    pending = payouts.in_process_payout(session, business.id)
    return Envelope(
        data=schemas.BalanceOut(
            balance=ledger.balance(session, Account.PENJUAL, business.id),
            pending_payout=pending and schemas.PendingPayout.model_validate(pending),
            hold=schemas.HoldInfo(
                manual=business.manual_hold_at is not None,
                manual_reason=business.manual_hold_reason,
                until=payouts.auto_hold_until(business),
                open_dispute=payouts.has_open_dispute(session, business.id),
            ),
            qris_fee_estimate_bps=app_settings.get(session, "qris_fee_estimate_bps"),
            payout_bank_fee_estimate=app_settings.get(session, "payout_bank_fee_estimate"),
        )
    )


@router.get("/me/ledger")
def my_ledger(
    user: CurrentUser, session: Db, paging: Paging, period: PeriodQuery
) -> Page[schemas.SellerEntryOut]:
    business = _seller(session, user)
    # Only the seller account: these entries add up to the balance.
    statement = period.apply(
        select(LedgerEntry).where(
            LedgerEntry.account == Account.PENJUAL, LedgerEntry.business_id == business.id
        ),
        LedgerEntry.created_at,
    ).order_by(LedgerEntry.created_at.desc(), LedgerEntry.id.desc())
    rows, meta = paginate(session, statement, paging)
    order_ids = {row.order_id for row in rows if row.order_id}
    sales = {
        order.id: (order, payment)
        for order, payment in session.execute(
            select(Order, Payment)
            .join(Payment, Payment.id == Order.paid_payment_id)
            .where(Order.id.in_(order_ids))
        )
    }
    data = []
    for row in rows:
        entry = schemas.SellerEntryOut(
            id=row.id,
            kind=row.event_key.split(":", 1)[0],
            amount=row.amount,
            order_id=row.order_id,
            note=row.note,
            created_at=row.created_at,
        )
        if entry.kind in ("complete", "uncomplete") and row.order_id in sales:
            order, payment = sales[row.order_id]
            entry = entry.model_copy(
                update={
                    "order_total": order.subtotal + order.shipping_cost,
                    "received": payment.credit_amount,
                    "infaq": order.infaq_amount,
                }
            )
        data.append(entry)
    return Page(data=data, meta=meta)


@router.get("/me/payouts")
def my_payouts(
    user: CurrentUser,
    session: Db,
    paging: Paging,
    period: PeriodQuery,
    status: PayoutStatus | None = None,
) -> Page[schemas.PayoutOut]:
    business = _seller(session, user)
    statement = select(Payout).where(Payout.business_id == business.id)
    if status:
        statement = statement.where(Payout.status == status)
    statement = period.apply(statement, Payout.created_at).order_by(
        Payout.created_at.desc(), Payout.id.desc()
    )
    rows, meta = paginate(session, statement, paging)
    return Page(data=[schemas.PayoutOut.model_validate(row) for row in rows], meta=meta)


@router.get("/me/payouts/{payout_id}")
def my_payout(payout_id: int, user: CurrentUser, session: Db) -> Envelope[schemas.PayoutOut]:
    business = _seller(session, user)
    record = session.get(Payout, payout_id)
    if record is None or record.business_id != business.id:
        raise not_found()
    return Envelope(data=schemas.PayoutOut.model_validate(record))


@router.get("/orders/{order_id}/refunds")
def order_refunds(
    order_id: int, user: CurrentUser, session: Db
) -> Envelope[list[schemas.PartyRefundOut]]:
    order = session.get(Order, order_id)
    if order is None:
        raise not_found()
    is_buyer = order.buyer_id == user.user_id
    if not is_buyer and session.get_one(Business, order.business_id).owner_id != user.user_id:
        raise not_found()
    rows = session.scalars(select(Refund).where(Refund.order_id == order_id).order_by(Refund.id))
    data = [schemas.PartyRefundOut.model_validate(row) for row in rows]
    if not is_buyer:
        data = [
            item.model_copy(update={"destination": None, "proof_file_id": None}) for item in data
        ]
    return Envelope(data=data)


@router.patch("/refunds/{refund_id}/destination")
def set_refund_destination(
    refund_id: int, body: schemas.DestinationIn, user: CurrentUser, session: Write
) -> Envelope[schemas.PartyRefundOut]:
    refund = session.get(Refund, refund_id)
    if refund is None or session.get_one(Order, refund.order_id).buyer_id != user.user_id:
        raise not_found()
    destination = body.model_dump()
    if refund.status == RefundStatus.MENUNGGU_DATA:
        payouts.move(session, refund, RefundStatus.MENUNGGU_DATA, destination=destination)
    elif refund.destination != destination:
        raise conflict("Refund sudah diproses, rekening tidak bisa diubah")
    return Envelope(data=schemas.PartyRefundOut.model_validate(refund))


@router.get("/infaq")
def infaq_summary(session: Db, settings: SettingsDep, paging: Paging) -> Envelope[schemas.InfaqOut]:
    balance = ledger.balance(session, Account.INFAQ)
    disbursed = session.scalar(select(func.coalesce(func.sum(Disbursement.amount), 0))) or 0
    statement = select(Disbursement).order_by(
        Disbursement.created_at.desc(), Disbursement.id.desc()
    )
    rows, meta = paginate(session, statement, paging)
    base = f"{settings.public_base_url.rstrip('/')}/api/v1/infaq/disbursements"
    return Envelope(
        data=schemas.InfaqOut(
            collected=balance + disbursed,
            disbursed=disbursed,
            balance=balance,
            disbursements=[
                schemas.PublicDisbursement(
                    id=row.id,
                    recipient=row.recipient,
                    amount=row.amount,
                    note=row.note,
                    created_at=row.created_at,
                    proof_url=f"{base}/{row.id}/proof",
                )
                for row in rows
            ],
            disbursement_count=meta.total,
        )
    )


@router.get("/infaq/disbursements/{disbursement_id}/proof", response_class=Response)
def disbursement_proof(disbursement_id: int, session: Db, settings: SettingsDep) -> Response:
    record = session.get(Disbursement, disbursement_id)
    if record is None:
        raise not_found()
    stored = session.get_one(StoredFile, record.public_proof_file_id)
    return Response(
        files.read_bytes(settings, stored),
        media_type=stored.mime,
        headers={"Content-Disposition": f'attachment; filename="penyaluran-{record.id}"'},
    )
