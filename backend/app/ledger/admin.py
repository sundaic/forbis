"""Finance endpoints for refunds, payouts and holds. Mounted by `router.py`."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import app_settings, files, mail
from app.core.audit import audit
from app.core.auth import Finance
from app.core.deps import ClientIp, Db, Write
from app.core.enums import (
    Account,
    FileKind,
    OrderStatus,
    PayoutStatus,
    RefundFault,
    RefundStatus,
)
from app.core.errors import conflict, invalid, not_found
from app.core.schemas import Envelope, Page, PageQuery, Period, paginate
from app.core.time import now_utc
from app.ledger import payouts, schemas
from app.ledger import service as ledger
from app.ledger.bookkeeping import _page, business_or_404
from app.models import (
    Business,
    LedgerEntry,
    Order,
    OrderEvent,
    Payment,
    Payout,
    Refund,
    SellerIdentity,
    User,
)
from app.order import state

router = APIRouter()

Paging = Annotated[PageQuery, Depends()]
PeriodQuery = Annotated[Period, Depends()]


def _refund(session: Session, refund_id: int) -> Refund:
    refund = session.get(Refund, refund_id)
    if refund is None:
        raise not_found()
    return refund


def _payout(session: Session, payout_id: int) -> Payout:
    record = session.get(Payout, payout_id)
    if record is None:
        raise not_found()
    return record


def _refund_out(refund: Refund) -> Envelope[schemas.RefundOut]:
    return Envelope(data=schemas.RefundOut.model_validate(refund))


def _payout_out(record: Payout) -> Envelope[schemas.PayoutOut]:
    return Envelope(data=schemas.PayoutOut.model_validate(record))


def _mail_user(session: Session, user_id: int, template: str, subject: str, text: str) -> None:
    mail.enqueue(session, session.get_one(User, user_id).email, template, subject, text)


# Refunds


@router.get("/admin/refunds")
def list_refunds(
    _: Finance,
    session: Db,
    paging: Paging,
    period: PeriodQuery,
    status: RefundStatus | None = None,
    business: int | None = None,
) -> Page[schemas.RefundOut]:
    statement = select(Refund)
    if status:
        statement = statement.where(Refund.status == status)
    if business is not None:
        statement = statement.join(Order, Order.id == Refund.order_id).where(
            Order.business_id == business
        )
    statement = period.apply(statement, Refund.created_at).order_by(
        Refund.created_at.desc(), Refund.id.desc()
    )
    return _page(session, statement, paging, schemas.RefundOut)


@router.get("/admin/refunds/{refund_id}")
def get_refund(refund_id: int, _: Finance, session: Db) -> Envelope[schemas.RefundOut]:
    return _refund_out(_refund(session, refund_id))


@router.post("/admin/refunds/{refund_id}/reopen")
def reopen_refund(
    refund_id: int, body: schemas.ReasonIn, admin: Finance, session: Write, ip: ClientIp
) -> Envelope[schemas.RefundOut]:
    """A transfer that failed goes back to the buyer to correct the account (F4)."""
    refund = _refund(session, refund_id)
    if refund.status == RefundStatus.MENUNGGU_DATA:
        return _refund_out(refund)
    payouts.move(
        session, refund, RefundStatus.DIPROSES, status=RefundStatus.MENUNGGU_DATA, admin_id=None
    )
    audit(
        session, admin.user_id, "refund.reopen", f"refund:{refund.id}", {"reason": body.reason}, ip
    )
    return _refund_out(refund)


@router.post("/admin/refunds/{refund_id}/process")
def process_refund(
    refund_id: int, admin: Finance, session: Write, ip: ClientIp
) -> Envelope[schemas.RefundOut]:
    refund = _refund(session, refund_id)
    if refund.status != RefundStatus.MENUNGGU_DATA:
        if refund.admin_id != admin.user_id:
            raise conflict("Refund sudah diproses admin lain")
        return _refund_out(refund)
    if not refund.destination:
        raise conflict("Pembeli belum mengisi rekening tujuan")
    payouts.move(
        session,
        refund,
        RefundStatus.MENUNGGU_DATA,
        status=RefundStatus.DIPROSES,
        admin_id=admin.user_id,
    )
    audit(session, admin.user_id, "refund.process", f"refund:{refund.id}", ip=ip)
    return _refund_out(refund)


@router.post("/admin/refunds/{refund_id}/sent")
def send_refund(
    refund_id: int, body: schemas.RefundSentIn, admin: Finance, session: Write, ip: ClientIp
) -> Envelope[schemas.RefundOut]:
    refund = _refund(session, refund_id)
    if refund.status == RefundStatus.TERKIRIM:
        if (refund.proof_file_id, refund.bank_fee) != (body.proof_file_id, body.bank_fee):
            raise conflict("Refund sudah ditandai terkirim dengan data berbeda")
        return _refund_out(refund)
    if refund.status != RefundStatus.DIPROSES:
        raise conflict("Proses refund terlebih dahulu")
    files.require_own_file(
        session, body.proof_file_id, admin.user_id, FileKind.BUKTI, "proof_file_id"
    )
    payouts.move(
        session,
        refund,
        RefundStatus.DIPROSES,
        status=RefundStatus.TERKIRIM,
        bank_fee=body.bank_fee,
        proof_file_id=body.proof_file_id,
        admin_id=admin.user_id,
    )
    order = session.get_one(Order, refund.order_id)
    ledger.refund_sent(session, refund, order.business_id)
    audit(
        session,
        admin.user_id,
        "refund.sent",
        f"refund:{refund.id}",
        {"amount": refund.amount, "bank_fee": refund.bank_fee},
        ip,
    )
    _mail_user(
        session,
        order.buyer_id,
        "refund_sent",
        "[Forbis] Dana pengembalian sudah dikirim",
        f"Dana pengembalian Rp{f'{refund.amount:,}'.replace(',', '.')} untuk pesanan "
        f"#{order.id} sudah ditransfer. Bukti transfer dapat dilihat di halaman pesanan.",
    )
    return _refund_out(refund)


@router.post("/admin/orders/{order_id}/refund")
def refund_order(
    order_id: int, body: schemas.OrderRefundIn, admin: Finance, session: Write, ip: ClientIp
) -> Envelope[schemas.RefundOut]:
    if body.fault == RefundFault.DUPLICATE:
        raise invalid("fault", "Pilih seller atau platform")
    order = session.get(Order, order_id)
    if order is None:
        raise not_found()
    if order.status == OrderStatus.DIREFUND:
        done = session.scalar(select(Refund).where(Refund.payment_id == order.paid_payment_id))
        mine = session.scalar(
            select(OrderEvent.id).where(
                OrderEvent.order_id == order.id,
                OrderEvent.from_status == OrderStatus.SELESAI,
                OrderEvent.to_status == OrderStatus.DIREFUND,
                OrderEvent.actor_id == admin.user_id,
            )
        )
        if done is not None and mine is not None:
            return _refund_out(done)
    if order.status != OrderStatus.SELESAI:
        raise conflict("Hanya pesanan selesai yang bisa direfund lewat menu ini")
    state.transition(
        session, order, OrderStatus.DIREFUND, actor_id=admin.user_id, reason=body.reason
    )
    ledger.uncomplete(session, order)
    refund = ledger.open_refund(
        session, session.get_one(Payment, order.paid_payment_id), body.fault
    )
    audit(
        session,
        admin.user_id,
        "order.refund",
        f"order:{order.id}",
        {"fault": body.fault, "reason": body.reason},
        ip,
    )
    _mail_user(
        session,
        order.buyer_id,
        "refund_opened",
        "[Forbis] Isi rekening pengembalian dana",
        f"Pesanan #{order.id} disetujui untuk pengembalian dana. "
        "Silakan isi rekening tujuan di halaman pesanan.",
    )
    _mail_user(
        session,
        session.get_one(Business, order.business_id).owner_id,
        "refund_opened_seller",
        "[Forbis] Pesanan Anda direfund",
        f"Pesanan #{order.id} direfund. Alasan: {body.reason}",
    )
    return _refund_out(refund)


# Payouts


@router.get("/admin/payouts")
def list_payouts(
    _: Finance,
    session: Db,
    paging: Paging,
    period: PeriodQuery,
    status: PayoutStatus | None = None,
    business: int | None = None,
) -> Page[schemas.PayoutOut]:
    statement = select(Payout)
    if status:
        statement = statement.where(Payout.status == status)
    if business is not None:
        statement = statement.where(Payout.business_id == business)
    statement = period.apply(statement, Payout.created_at).order_by(
        Payout.created_at.desc(), Payout.id.desc()
    )
    return _page(session, statement, paging, schemas.PayoutOut)


@router.get("/admin/payouts/eligible")
def eligible_payouts(_: Finance, session: Db, paging: Paging) -> Page[schemas.EligibleOut]:
    estimate = app_settings.get(session, "payout_bank_fee_estimate")
    balance = (
        select(func.coalesce(func.sum(LedgerEntry.amount), 0))
        .where(LedgerEntry.account == Account.PENJUAL, LedgerEntry.business_id == Business.id)
        .scalar_subquery()
    )
    disputed = select(Order.business_id).where(Order.status == OrderStatus.KOMPLAIN)
    busy = select(Payout.business_id).where(Payout.status == PayoutStatus.DIPROSES)
    statement = (
        select(Business)
        .where(
            # A balance that does not cover the transfer fee waits for the next period.
            balance > estimate,
            Business.manual_hold_at.is_(None),
            (Business.payout_hold_until.is_(None)) | (Business.payout_hold_until <= now_utc()),
            Business.bank_name.is_not(None),
            Business.bank_account.is_not(None),
            Business.bank_holder.is_not(None),
            Business.id.not_in(disputed),
            Business.id.not_in(busy),
        )
        .order_by(Business.id)
    )
    rows, meta = paginate(session, statement, paging)
    data = [
        schemas.EligibleOut(
            business_id=row.id,
            name=row.name,
            balance=ledger.balance(session, Account.PENJUAL, row.id),
            bank_name=row.bank_name,
            bank_account=row.bank_account,
            bank_holder=row.bank_holder,
            holder_mismatch=_holder_mismatch(session, row),
            bank_fee_estimate=estimate,
        )
        for row in rows
    ]
    return Page(data=data, meta=meta)


@router.post("/admin/payouts", status_code=201)
def create_payout(
    body: schemas.PayoutIn, admin: Finance, session: Write, ip: ClientIp, response: Response
) -> Envelope[schemas.PayoutOut]:
    current = payouts.in_process_payout(session, body.business_id)
    if current is not None and (current.amount, current.bank_fee, current.admin_id) == (
        body.amount,
        body.bank_fee,
        admin.user_id,
    ):
        response.status_code = 200
        return _payout_out(current)
    record = payouts.create_payout(
        session, body.business_id, body.amount, body.bank_fee, admin.user_id
    )
    audit(
        session,
        admin.user_id,
        "payout.create",
        f"payout:{record.id}",
        {"business_id": body.business_id, "amount": body.amount, "bank_fee": body.bank_fee},
        ip,
    )
    return _payout_out(record)


@router.post("/admin/payouts/{payout_id}/sent")
def send_payout(
    payout_id: int, body: schemas.ProofIn, admin: Finance, session: Write, ip: ClientIp
) -> Envelope[schemas.PayoutOut]:
    record = _payout(session, payout_id)
    if record.status == PayoutStatus.TERKIRIM and record.proof_file_id == body.proof_file_id:
        return _payout_out(record)
    if record.status != PayoutStatus.DIPROSES:
        raise conflict(f"Pencairan sudah berstatus {record.status}")
    files.require_own_file(
        session, body.proof_file_id, admin.user_id, FileKind.BUKTI, "proof_file_id"
    )
    payouts.move(
        session,
        record,
        PayoutStatus.DIPROSES,
        status=PayoutStatus.TERKIRIM,
        proof_file_id=body.proof_file_id,
    )
    audit(session, admin.user_id, "payout.sent", f"payout:{record.id}", ip=ip)
    _mail_user(
        session,
        session.get_one(Business, record.business_id).owner_id,
        "payout_sent",
        "[Forbis] Pencairan sudah dikirim",
        f"Pencairan #{record.id} sudah ditransfer. Bukti transfer ada di riwayat pencairan.",
    )
    return _payout_out(record)


@router.post("/admin/payouts/{payout_id}/failed")
def fail_payout(
    payout_id: int, body: schemas.ReasonIn, admin: Finance, session: Write, ip: ClientIp
) -> Envelope[schemas.PayoutOut]:
    record = _payout(session, payout_id)
    if record.status == PayoutStatus.GAGAL and record.failure_reason == body.reason:
        return _payout_out(record)
    if record.status != PayoutStatus.DIPROSES:
        raise conflict(f"Pencairan sudah berstatus {record.status}")
    payouts.move(
        session,
        record,
        PayoutStatus.DIPROSES,
        status=PayoutStatus.GAGAL,
        failure_reason=body.reason,
    )
    ledger.payout_reversal(session, record)
    audit(
        session,
        admin.user_id,
        "payout.failed",
        f"payout:{record.id}",
        {"reason": body.reason},
        ip,
    )
    _mail_user(
        session,
        session.get_one(Business, record.business_id).owner_id,
        "payout_failed",
        "[Forbis] Pencairan gagal",
        f"Pencairan #{record.id} gagal: {body.reason}. Saldo Anda sudah dikembalikan.",
    )
    return _payout_out(record)


# Payout hold


def _hold_out(business: Business) -> Envelope[schemas.HoldOut]:
    return Envelope(
        data=schemas.HoldOut(
            business_id=business.id,
            manual_hold_at=business.manual_hold_at,
            manual_hold_reason=business.manual_hold_reason,
            payout_hold_until=business.payout_hold_until,
        )
    )


@router.post("/admin/businesses/{business_id}/hold")
def hold_business_payouts(
    business_id: int, body: schemas.ReasonIn, admin: Finance, session: Write, ip: ClientIp
) -> Envelope[schemas.HoldOut]:
    business = business_or_404(session, business_id)
    if business.manual_hold_at is None:
        business.manual_hold_at = now_utc()
        business.manual_hold_reason = body.reason
        audit(
            session,
            admin.user_id,
            "payout.hold",
            f"business:{business.id}",
            {"reason": body.reason},
            ip,
        )
    elif business.manual_hold_reason != body.reason:
        raise conflict("Pencairan usaha ini sudah ditahan")
    return _hold_out(business)


@router.post("/admin/businesses/{business_id}/release-hold")
def release_business_payouts(
    business_id: int, body: schemas.ReasonIn, admin: Finance, session: Write, ip: ClientIp
) -> Envelope[schemas.HoldOut]:
    """Manual hold only: the automatic one after a bank or email change cannot be lifted."""
    business = business_or_404(session, business_id)
    if business.manual_hold_at is not None:
        business.manual_hold_at = None
        business.manual_hold_reason = None
        audit(
            session,
            admin.user_id,
            "payout.release_hold",
            f"business:{business.id}",
            {"reason": body.reason},
            ip,
        )
    return _hold_out(business)


def _holder_mismatch(session: Session, business: Business) -> bool:
    legal_name = session.scalar(
        select(SellerIdentity.legal_name).where(SellerIdentity.business_id == business.id)
    )
    if legal_name is None:
        return True

    def normal(value: str) -> str:
        return " ".join(value.casefold().split())

    return normal(legal_name) != normal(business.bank_holder or "")
