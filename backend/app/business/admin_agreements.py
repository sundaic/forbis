"""Superadmin view of agreement versions and upload of the stamped copy."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.business import agreement
from app.business.admin_schemas import (
    AgreementDetail,
    AgreementPartnerOut,
    AgreementSummary,
    DocumentIn,
    DocumentOut,
)
from app.core import files
from app.core.audit import audit
from app.core.auth import SuperAdmin
from app.core.deps import ClientIp, Db, Write
from app.core.enums import FileKind, Party
from app.core.errors import conflict, invalid, not_found
from app.core.schemas import Envelope, Page, PageQuery, paginate
from app.core.time import now_utc
from app.models import AgreementDocument, AgreementSignature, AgreementVersion, Business

router = APIRouter()


def _counts(session: Session, version_ids: list[int]) -> dict[tuple[int, str], int]:
    rows = session.execute(
        select(AgreementSignature.version_id, AgreementSignature.party, func.count())
        .where(AgreementSignature.version_id.in_(version_ids))
        .group_by(AgreementSignature.version_id, AgreementSignature.party)
    )
    return {(version_id, party): count for version_id, party, count in rows}


def _summary(version: AgreementVersion, counts: dict[tuple[int, str], int]) -> AgreementSummary:
    return AgreementSummary(
        id=version.id,
        version=version.version,
        sha256=version.sha256,
        published_at=version.published_at,
        deadline_at=version.deadline_at,
        seller_signed=counts.get((version.id, Party.SELLER), 0),
        countersigned=counts.get((version.id, Party.FORBIS), 0),
    )


@router.get("/admin/agreements")
def list_agreements(
    admin: SuperAdmin, session: Db, query: Annotated[PageQuery, Depends()]
) -> Page[AgreementSummary]:
    rows, meta = paginate(
        session,
        select(AgreementVersion).order_by(
            AgreementVersion.published_at.desc(), AgreementVersion.id.desc()
        ),
        query,
    )
    counts = _counts(session, [row.id for row in rows])
    return Page(data=[_summary(row, counts) for row in rows], meta=meta)


@router.get("/admin/agreements/{agreement_id}")
def get_agreement_version(
    agreement_id: int, admin: SuperAdmin, session: Db
) -> Envelope[AgreementDetail]:
    version = session.get(AgreementVersion, agreement_id)
    if version is None:
        raise not_found()
    documents = {
        document.business_id: document.file_id
        for document in session.scalars(
            select(AgreementDocument).where(AgreementDocument.version_id == version.id)
        )
    }
    # shortcut: every signer in one response; paginate when partners reach the thousands.
    rows = session.execute(
        select(AgreementSignature, Business)
        .join(Business, Business.id == AgreementSignature.business_id)
        .where(AgreementSignature.version_id == version.id)
        .order_by(Business.id, AgreementSignature.id)
    )
    partners: dict[int, AgreementPartnerOut] = {}
    for signature, business in rows:
        partner = partners.setdefault(
            business.id,
            AgreementPartnerOut(
                business_id=business.id,
                name=business.name,
                status=business.status,
                seller_signed_at=None,
                forbis_signed_at=None,
                document_file_id=documents.get(business.id),
            ),
        )
        if signature.party == Party.SELLER:
            partner.seller_signed_at = signature.created_at
        else:
            partner.forbis_signed_at = signature.created_at
    return Envelope(
        data=AgreementDetail(
            **_summary(version, _counts(session, [version.id])).model_dump(),
            content_html=agreement.to_html(agreement.content_for(version, None)),
            businesses=list(partners.values()),
        )
    )


@router.post("/admin/agreements/{version_id}/businesses/{business_id}/document")
def upload_agreement_document(
    version_id: int,
    business_id: int,
    body: DocumentIn,
    admin: SuperAdmin,
    session: Write,
    ip: ClientIp,
) -> Envelope[DocumentOut]:
    if session.get(AgreementVersion, version_id) is None or (
        session.get(Business, business_id) is None
    ):
        raise not_found()
    parties = {row.party for row in agreement.signatures_of(session, version_id, business_id)}
    if parties != {Party.SELLER, Party.FORBIS}:
        raise conflict("Perjanjian belum ditandatangani kedua pihak")
    stored = files.require_own_file(session, body.file_id, admin.user_id, FileKind.BUKTI)
    if stored.mime != "application/pdf":
        raise invalid("file_id", "Dokumen bermeterai harus berupa PDF")
    document = session.scalar(
        select(AgreementDocument).where(
            AgreementDocument.version_id == version_id,
            AgreementDocument.business_id == business_id,
        )
    )
    if document is None or document.file_id != stored.id:
        if document is None:
            document = AgreementDocument(version_id=version_id, business_id=business_id)
            session.add(document)
        document.file_id, document.sha256 = stored.id, stored.sha256
        document.stamped_at, document.stamped_by = now_utc(), admin.user_id
        audit(
            session,
            admin.user_id,
            "agreement.document_uploaded",
            f"business:{business_id}",
            {"version_id": version_id, "sha256": stored.sha256},
            ip,
        )
        session.flush()
    assert document.stamped_at  # noqa: S101 - set on every insert above
    return Envelope(
        data=DocumentOut(
            version_id=version_id,
            business_id=business_id,
            file_id=document.file_id,
            sha256=document.sha256,
            stamped_at=document.stamped_at,
        )
    )
