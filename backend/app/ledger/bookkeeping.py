"""Finance endpoints for infaq, reconciliation and the ledger. Mounted by `router.py`."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Response
from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.core import files
from app.core.audit import alert, audit
from app.core.auth import Finance
from app.core.deps import ClientIp, Db, SettingsDep, Write
from app.core.enums import Account, FileKind
from app.core.errors import conflict, invalid, not_found
from app.core.schemas import Envelope, Output, Page, PageQuery, Period, paginate
from app.ledger import payouts, schemas
from app.ledger import service as ledger
from app.models import Business, Disbursement, LedgerEntry, Reconciliation, StoredFile

router = APIRouter()

Paging = Annotated[PageQuery, Depends()]
PeriodQuery = Annotated[Period, Depends()]


def _page[M: Output](
    session: Session, statement: Select[Any], paging: PageQuery, model: type[M]
) -> Page[M]:
    rows, meta = paginate(session, statement, paging)
    return Page(data=[model.model_validate(row) for row in rows], meta=meta)


def business_or_404(session: Session, business_id: int) -> Business:
    business = session.get(Business, business_id)
    if business is None:
        raise not_found("Usaha tidak ditemukan")
    return business


# Infaq disbursements


@router.get("/admin/disbursements")
def list_disbursements(
    _: Finance, session: Db, paging: Paging, period: PeriodQuery
) -> Page[schemas.DisbursementOut]:
    statement = period.apply(select(Disbursement), Disbursement.created_at).order_by(
        Disbursement.created_at.desc(), Disbursement.id.desc()
    )
    return _page(session, statement, paging, schemas.DisbursementOut)


@router.post("/admin/disbursements", status_code=201)
def create_disbursement(
    body: schemas.DisbursementIn,
    admin: Finance,
    session: Write,
    ip: ClientIp,
    response: Response,
) -> Envelope[schemas.DisbursementOut]:
    # One transfer proof is one disbursement, so a repeated request cannot pay twice.
    existing = session.scalar(
        select(Disbursement).where(Disbursement.proof_file_id == body.proof_file_id)
    )
    if existing is not None:
        same = (existing.recipient, existing.amount, existing.bank_fee, existing.admin_id)
        if same != (body.recipient, body.amount, body.bank_fee, admin.user_id):
            raise conflict("Bukti ini sudah dipakai untuk penyaluran lain")
        response.status_code = 200
        return Envelope(data=schemas.DisbursementOut.model_validate(existing))
    files.require_own_file(
        session, body.proof_file_id, admin.user_id, FileKind.BUKTI, "proof_file_id"
    )
    public = files.require_own_file(
        session,
        body.public_proof_file_id,
        admin.user_id,
        FileKind.BUKTI,
        "public_proof_file_id",
    )
    original = session.get_one(StoredFile, body.proof_file_id)
    if public.sha256 == original.sha256:
        raise invalid("public_proof_file_id", "Unggah salinan yang data rekeningnya sudah ditutup")
    if body.amount > ledger.balance(session, Account.INFAQ):
        raise conflict("Jumlah melebihi saldo infaq")
    record = Disbursement(**body.model_dump(), admin_id=admin.user_id)
    session.add(record)
    session.flush()
    ledger.disbursement(session, record)
    audit(
        session,
        admin.user_id,
        "disbursement.create",
        f"disbursement:{record.id}",
        {"recipient": record.recipient, "amount": record.amount, "bank_fee": record.bank_fee},
        ip,
    )
    return Envelope(data=schemas.DisbursementOut.model_validate(record))


# Reconciliation


@router.get("/admin/reconciliations")
def list_reconciliations(
    _: Finance, session: Db, paging: Paging, period: PeriodQuery
) -> Page[schemas.ReconciliationOut]:
    statement = period.apply(select(Reconciliation), Reconciliation.created_at).order_by(
        Reconciliation.created_at.desc(), Reconciliation.id.desc()
    )
    return _page(session, statement, paging, schemas.ReconciliationOut)


@router.post("/admin/reconciliations", status_code=201)
def create_reconciliation(
    body: schemas.ReconciliationIn,
    admin: Finance,
    session: Write,
    settings: SettingsDep,
    ip: ClientIp,
) -> Envelope[schemas.ReconciliationOut]:
    expected = payouts.expected_funds(session)
    difference = body.buatqris_balance + body.bank_balance + body.in_transit - expected
    record = Reconciliation(
        **body.model_dump(), admin_id=admin.user_id, expected=expected, difference=difference
    )
    session.add(record)
    session.flush()
    audit(
        session,
        admin.user_id,
        "reconciliation.create",
        f"reconciliation:{record.id}",
        {"difference": difference},
        ip,
    )
    if difference:
        alert(
            session,
            settings,
            "reconciliation_mismatch",
            f"Rekonsiliasi #{record.id} selisih {difference}; pencairan ditahan",
        )
    return Envelope(data=schemas.ReconciliationOut.model_validate(record))


# Ledger


def _ledger_statement(
    period: Period, account: Account | None, business: int | None
) -> Select[LedgerEntry]:
    statement = select(LedgerEntry)
    if account:
        statement = statement.where(LedgerEntry.account == account)
    if business is not None:
        statement = statement.where(LedgerEntry.business_id == business)
    return period.apply(statement, LedgerEntry.created_at).order_by(
        LedgerEntry.created_at.desc(), LedgerEntry.id.desc()
    )


@router.get("/admin/ledger")
def list_ledger(
    _: Finance,
    session: Db,
    paging: Paging,
    period: PeriodQuery,
    account: Account | None = None,
    business: int | None = None,
) -> Page[schemas.LedgerEntryOut]:
    statement = _ledger_statement(period, account, business)
    return _page(session, statement, paging, schemas.LedgerEntryOut)


@router.get("/admin/ledger-adjustments")
def list_adjustments(
    _: Finance,
    session: Db,
    paging: Paging,
    period: PeriodQuery,
    account: Account | None = None,
    business: int | None = None,
) -> Page[schemas.LedgerEntryOut]:
    statement = _ledger_statement(period, account, business).where(
        LedgerEntry.event_key.startswith("adj:")
    )
    return _page(session, statement, paging, schemas.LedgerEntryOut)


@router.post("/admin/ledger-adjustments", status_code=201)
def create_adjustment(
    body: schemas.AdjustmentIn, admin: Finance, session: Write, ip: ClientIp, response: Response
) -> Envelope[schemas.LedgerEntryOut]:
    if body.amount == 0:
        raise invalid("amount", "Nominal tidak boleh nol")
    if (body.account == Account.PENJUAL) != (body.business_id is not None):
        raise invalid("business_id", "Diisi hanya untuk akun penjual")
    if body.business_id is not None:
        business_or_404(session, body.business_id)
    key = f"adj:{body.reference}"
    created = ledger.adjustment(
        session, body.reference, body.account, body.amount, body.note, body.business_id
    )
    entry = session.scalars(select(LedgerEntry).where(LedgerEntry.event_key == key)).one()
    if created:
        audit(
            session,
            admin.user_id,
            "ledger.adjustment",
            key,
            {"account": body.account, "amount": body.amount, "business_id": body.business_id},
            ip,
        )
    elif (entry.account, entry.amount, entry.business_id) != (
        body.account,
        body.amount,
        body.business_id,
    ):
        raise conflict("Referensi sudah dipakai untuk koreksi lain")
    else:
        response.status_code = 200
    return Envelope(data=schemas.LedgerEntryOut.model_validate(entry))
