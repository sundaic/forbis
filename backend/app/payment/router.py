import hashlib
import hmac
from datetime import date, datetime, timedelta
from datetime import time as clock
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Query, Request
from pydantic import ValidationError
from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.core import app_settings, files, mail
from app.core.audit import alert, audit
from app.core.auth import CurrentUser, Finance
from app.core.config import Settings
from app.core.db import write_session
from app.core.deps import ClientIp, Db, EngineDep, SettingsDep, Write
from app.core.enums import FileKind, OrderStatus, PaymentStatus, ProofDecision
from app.core.errors import AppError, conflict, not_found
from app.core.schemas import Envelope, Ok, Page, PageQuery, paginate
from app.core.time import WIB, now_utc
from app.models import Order, Payment, PaymentProof, User, WebhookEvent
from app.payment import buatqris, service
from app.payment.schemas import (
    AdminPaymentOut,
    ConfirmManualIn,
    PaymentOut,
    ProofIn,
    ProofOut,
    RejectIn,
    WebhookEventOut,
    WebhookPayload,
)

router = APIRouter(prefix="/api/v1", tags=["payment"])
webhook_router = APIRouter(tags=["webhook"])

MAX_WEBHOOK_BYTES = 16 * 1024

Paging = Annotated[PageQuery, Depends()]


def _provider_down() -> AppError:
    return AppError(502, "PROVIDER_ERROR", "Layanan pembayaran sedang bermasalah, coba lagi")


def _own_order(session: Session, order_id: int, user_id: int) -> Order:
    order = session.get(Order, order_id)
    if order is None or order.buyer_id != user_id:
        raise not_found("Pesanan tidak ditemukan")
    return order


def _latest_payment(session: Session, order_id: int) -> Payment | None:
    """The newest payment the buyer could actually have paid."""
    return session.scalar(
        select(Payment)
        .where(Payment.order_id == order_id, Payment.transaction_id.is_not(None))
        .order_by(Payment.id.desc())
        .limit(1)
    )


@router.post("/orders/{order_id}/payments")
def create_payment(
    order_id: int, user: CurrentUser, engine: EngineDep, settings: SettingsDep
) -> Envelope[PaymentOut]:
    with write_session(engine) as session:
        order = _own_order(session, order_id, user.user_id)
        if not app_settings.get(session, "payments_enabled"):
            raise conflict("Pembayaran sedang dinonaktifkan", "PAYMENTS_DISABLED")
        if order.status != OrderStatus.MENUNGGU_BAYAR:
            raise conflict("Pesanan ini tidak sedang menunggu pembayaran")
        service.expire_stale(session, Payment.order_id == order_id)
        pending = session.scalar(
            select(Payment).where(
                Payment.order_id == order_id, Payment.status == PaymentStatus.PENDING
            )
        )
        if pending is not None:
            return Envelope(data=PaymentOut.model_validate(pending))
        payment = Payment(
            order_id=order_id,
            amount=order.subtotal + order.shipping_cost,
            fee_by=settings.buatqris_fee_by,
            expired_at=now_utc() + service.PLACEHOLDER_LIFETIME,
        )
        session.add(payment)

    try:
        qr = buatqris.create_qris(settings, payment.amount, f"Pesanan Forbis #{order_id}")
        if qr.amount != payment.amount:
            raise buatqris.ProviderError("api_create_qris: nominal tidak cocok")
    except buatqris.ProviderError as error:
        service.log.warning("payment %s: %s", payment.id, error)
        with write_session(engine) as session:
            session.get_one(Payment, payment.id).status = PaymentStatus.FAILED
        raise _provider_down() from None

    with write_session(engine) as session:
        row = session.get_one(Payment, payment.id)
        row.transaction_id = qr.transaction_id
        row.total_amount = qr.total_amount
        row.amount_uniq = qr.amount_uniq
        row.admin_fee = qr.admin_fee
        row.credit_amount = qr.credit_amount
        row.qr_url = qr.qr_url
        row.expired_at = qr.expired_at
    return Envelope(data=PaymentOut.model_validate(row))


@router.get("/orders/{order_id}/payments")
def list_payments(order_id: int, user: CurrentUser, session: Db, query: Paging) -> Page[PaymentOut]:
    _own_order(session, order_id, user.user_id)
    statement = (
        select(Payment)
        .where(Payment.order_id == order_id)
        .order_by(Payment.created_at.desc(), Payment.id.desc())
    )
    rows, meta = paginate(session, statement, query)
    return Page(data=[PaymentOut.model_validate(row) for row in rows], meta=meta)


@router.post("/orders/{order_id}/check-payment")
def check_payment(
    order_id: int, user: CurrentUser, engine: EngineDep, settings: SettingsDep
) -> Envelope[PaymentOut]:
    with Session(engine) as session:
        _own_order(session, order_id, user.user_id)
        payment = _latest_payment(session, order_id)
    if payment is None:
        raise not_found("Belum ada pembayaran untuk pesanan ini")
    try:
        service.check(engine, settings, payment.id)
    except buatqris.ProviderError as error:
        service.log.warning("payment %s: %s", payment.id, error)
        raise _provider_down() from None
    with Session(engine) as session:
        return Envelope(data=PaymentOut.model_validate(session.get_one(Payment, payment.id)))


@router.post("/orders/{order_id}/payment-proof")
def upload_proof(
    order_id: int, body: ProofIn, user: CurrentUser, session: Write
) -> Envelope[ProofOut]:
    _own_order(session, order_id, user.user_id)
    payment = _latest_payment(session, order_id)
    if payment is None:
        raise conflict("Belum ada pembayaran untuk pesanan ini")
    files.require_own_file(session, body.file_id, user.user_id, FileKind.BUKTI)
    proof = session.scalar(
        select(PaymentProof).where(
            PaymentProof.payment_id == payment.id, PaymentProof.file_id == body.file_id
        )
    )
    if proof is None:
        if payment.status == PaymentStatus.SUCCESS:
            raise conflict("Pembayaran ini sudah diterima")
        proof = PaymentProof(payment_id=payment.id, file_id=body.file_id, note=body.note)
        session.add(proof)
        session.flush()
    return Envelope(data=ProofOut.model_validate(proof))


def _day_start(day: date) -> datetime:
    return datetime.combine(day, clock.min, tzinfo=WIB)


@router.get("/admin/payments")
def admin_list_payments(
    admin: Finance,
    session: Db,
    query: Paging,
    status: PaymentStatus | None = None,
    business: int | None = None,
    start: Annotated[date | None, Query(alias="from")] = None,
    end: Annotated[date | None, Query(alias="to")] = None,
) -> Page[AdminPaymentOut]:
    statement: Select[Any] = select(Payment).order_by(Payment.created_at.desc(), Payment.id.desc())
    if status is not None:
        statement = statement.where(Payment.status == status)
    if business is not None:
        statement = statement.join(Order, Order.id == Payment.order_id).where(
            Order.business_id == business
        )
    if start is not None:
        statement = statement.where(Payment.created_at >= _day_start(start))
    if end is not None:
        statement = statement.where(Payment.created_at < _day_start(end) + timedelta(days=1))
    rows, meta = paginate(session, statement, query)
    return Page(data=[AdminPaymentOut.model_validate(row) for row in rows], meta=meta)


@router.get("/admin/payment-proofs")
def admin_list_proofs(
    admin: Finance,
    session: Db,
    query: Paging,
    status: Literal["menunggu", "diterima", "ditolak"] | None = None,
) -> Page[ProofOut]:
    statement = select(PaymentProof).order_by(
        PaymentProof.created_at.desc(), PaymentProof.id.desc()
    )
    if status == "menunggu":
        statement = statement.where(PaymentProof.decision.is_(None))
    elif status is not None:
        statement = statement.where(PaymentProof.decision == status)
    rows, meta = paginate(session, statement, query)
    return Page(data=[ProofOut.model_validate(row) for row in rows], meta=meta)


@router.post("/admin/payment-proofs/{proof_id}/reject")
def reject_proof(
    proof_id: int, body: RejectIn, admin: Finance, session: Write, ip: ClientIp
) -> Envelope[ProofOut]:
    proof = session.get(PaymentProof, proof_id)
    if proof is None:
        raise not_found()
    if proof.decision == ProofDecision.DITERIMA:
        raise conflict("Bukti ini sudah diterima")
    if proof.decision is None:
        # The write transaction holds the database lock, so no one else can decide in between.
        proof.decision = ProofDecision.DITOLAK
        proof.reviewed_by = admin.user_id
        order = session.get_one(Order, session.get_one(Payment, proof.payment_id).order_id)
        mail.enqueue(
            session,
            session.get_one(User, order.buyer_id).email,
            "payment_proof_rejected",
            f"[Forbis] Bukti pembayaran pesanan #{order.id} ditolak",
            f"Bukti pembayaran untuk pesanan #{order.id} ditolak.\nAlasan: {body.reason}",
        )
        audit(
            session,
            admin.user_id,
            "payment.proof_rejected",
            f"payment_proof:{proof.id}",
            {"reason": body.reason},
            ip,
        )
    return Envelope(data=ProofOut.model_validate(proof))


@router.post("/admin/payments/{payment_id}/confirm-manual")
def confirm_manual(
    payment_id: int,
    body: ConfirmManualIn,
    admin: Finance,
    engine: EngineDep,
    settings: SettingsDep,
    ip: ClientIp,
) -> Envelope[AdminPaymentOut]:
    with Session(engine) as session:
        payment = session.get(Payment, payment_id)
    if payment is None:
        raise not_found()
    if payment.transaction_id is None:
        raise conflict("Pembayaran ini tidak pernah punya QR")
    try:
        asked = service.check(engine, settings, payment_id)
    except buatqris.ProviderError as error:
        service.log.warning("payment %s: %s", payment_id, error)
        raise _provider_down() from None
    if not asked:
        raise conflict("Status baru saja dicek, coba lagi dalam 20 detik")

    with write_session(engine) as session:
        payment = session.get_one(Payment, payment_id)
        if payment.status == PaymentStatus.SUCCESS:
            # Either this request is a retry, or the check above already settled it.
            if payment.manual_ref not in (None, body.manual_ref):
                raise conflict("Pembayaran sudah dikonfirmasi dengan referensi lain")
            return Envelope(data=AdminPaymentOut.model_validate(payment))
        files.require_own_file(
            session, body.proof_file_id, admin.user_id, FileKind.BUKTI, "proof_file_id"
        )
        if session.scalar(select(Payment.id).where(Payment.manual_ref == body.manual_ref)):
            raise conflict("Nomor referensi sudah dipakai")
        # The unique code never reaches our balance, so a buyer who skipped it still paid in full.
        billed = payment.total_amount or payment.amount
        exact = body.amount_received in (billed, billed - (payment.amount_uniq or 0))
        # shortcut: a wrong amount is credited minus the quoted fee; reconciliation corrects any
        # difference with a ledger adjustment.
        credit = (
            payment.credit_amount
            if exact
            else max(body.amount_received - (payment.admin_fee or 0), 0)
        )
        payment.manual_ref = body.manual_ref
        service.apply_result(
            session,
            settings,
            payment,
            service.Result(
                status=PaymentStatus.SUCCESS,
                source="manual",
                total_amount=body.amount_received,
                credit_amount=credit,
                exact=exact,
            ),
        )
        # Also keeps the file from being cleaned up as an orphan.
        session.add(
            PaymentProof(
                payment_id=payment_id,
                file_id=body.proof_file_id,
                note=f"Konfirmasi manual {body.manual_ref}",
                reviewed_by=admin.user_id,
                decision=ProofDecision.DITERIMA,
            )
        )
        audit(
            session,
            admin.user_id,
            "payment.confirm_manual",
            f"payment:{payment_id}",
            {
                "manual_ref": body.manual_ref,
                "amount_received": body.amount_received,
                "exact": exact,
            },
            ip,
        )
    return Envelope(data=AdminPaymentOut.model_validate(payment))


@router.get("/admin/webhook-events")
def list_webhook_events(
    admin: Finance,
    session: Db,
    query: Paging,
    outcome: Annotated[str | None, Query(max_length=30)] = None,
    handled: bool | None = None,
) -> Page[WebhookEventOut]:
    statement = select(WebhookEvent).order_by(
        WebhookEvent.created_at.desc(), WebhookEvent.id.desc()
    )
    if outcome is not None:
        statement = statement.where(WebhookEvent.outcome == outcome)
    if handled is not None:
        column = WebhookEvent.handled_at
        statement = statement.where(column.is_not(None) if handled else column.is_(None))
    rows, meta = paginate(session, statement, query)
    return Page(data=[WebhookEventOut.model_validate(row) for row in rows], meta=meta)


@router.patch("/admin/webhook-events/{event_id}")
def handle_webhook_event(
    event_id: int, admin: Finance, session: Write, ip: ClientIp
) -> Envelope[WebhookEventOut]:
    event = session.get(WebhookEvent, event_id)
    if event is None:
        raise not_found()
    if event.handled_at is None:
        event.handled_at = now_utc()
        event.handled_by = admin.user_id
        audit(session, admin.user_id, "payment.webhook_handled", f"webhook_event:{event.id}", ip=ip)
    return Envelope(data=WebhookEventOut.model_validate(event))


async def _raw_body(request: Request) -> bytes:
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_WEBHOOK_BYTES:
            raise AppError(413, "FILE_TOO_LARGE", "Isi permintaan terlalu besar")
    return bytes(body)


def _receive(
    session: Session, settings: Settings, payload: WebhookPayload
) -> tuple[str, Payment | None]:
    if payload.is_test != settings.buatqris_test:
        return "is_test_mismatch", None
    payment = session.scalar(
        select(Payment).where(Payment.transaction_id == payload.transaction_id)
    )
    if payment is None:
        return "unknown_transaction", None
    if payload.amount != payment.amount:
        return "amount_mismatch", payment
    changed = service.apply_result(
        session,
        settings,
        payment,
        service.Result(
            status=payload.status,
            source="webhook",
            total_amount=payload.total_amount,
            credit_amount=payload.credit_amount,
            admin_fee=payload.admin_fee,
            paid_at=payload.paid_at,
        ),
    )
    return "applied" if changed else "no_change", payment


def _parse(raw: bytes) -> WebhookPayload | None:
    try:
        payload = WebhookPayload.model_validate_json(raw)
    except ValidationError:
        return None
    return payload if payload.event == f"payment.{payload.status}" else None


@webhook_router.post("/webhooks/buatqris")
def buatqris_webhook(
    request: Request,
    raw: Annotated[bytes, Depends(_raw_body)],
    engine: EngineDep,
    settings: SettingsDep,
) -> Envelope[Ok]:
    secret = settings.buatqris_signing_secret.get_secret_value().encode()
    expected = "sha256=" + hmac.new(secret, raw, hashlib.sha256).hexdigest()
    given = request.headers.get("x-buatqris-signature", "")
    # An unset secret would make every signature forgeable.
    if not secret or not hmac.compare_digest(given.encode("latin-1"), expected.encode()):
        raise AppError(401, "UNAUTHENTICATED", "Tanda tangan tidak valid")

    digest = hashlib.sha256(raw).hexdigest()
    payload = _parse(raw)

    with write_session(engine) as session:
        outcome, payment = (
            ("invalid_payload", None) if payload is None else _receive(session, settings, payload)
        )
        session.add(
            WebhookEvent(
                body_sha256=digest,
                transaction_id=payload.transaction_id if payload else None,
                amount=payload.amount if payload else None,
                is_test=payload.is_test if payload else None,
                outcome=outcome,
                payment_id=payment.id if payment else None,
            )
        )
        if outcome not in ("applied", "no_change"):
            reference = payload.transaction_id if payload else digest[:16]
            alert(
                session,
                settings,
                f"webhook_{outcome}:{reference}",
                f"Webhook BuatQris diabaikan ({outcome}), transaksi {reference}.",
            )
    return Envelope(data=Ok())
