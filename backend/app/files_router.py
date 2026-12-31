from typing import Annotated

from fastapi import APIRouter, File, Form, Response, UploadFile
from pydantic import BaseModel
from sqlalchemy import exists, or_, select
from sqlalchemy.orm import Session

from app.core import files
from app.core.audit import audit
from app.core.auth import CurrentUser, Principal
from app.core.constants import MAX_UPLOAD_BYTES
from app.core.db import write_session
from app.core.deps import ClientIp, Db, EngineDep, SettingsDep
from app.core.enums import FileKind, Role
from app.core.errors import not_found
from app.core.ratelimit import hit
from app.core.schemas import Envelope
from app.models import (
    AgreementDocument,
    Business,
    Dispute,
    DisputeMessage,
    Order,
    Payout,
    Refund,
    StoredFile,
    Ticket,
    TicketMessage,
)

UPLOADS_PER_DAY = 50
ADMIN_READABLE = {
    Role.VERIFIKATOR: {
        FileKind.KTP,
        FileKind.SELFIE,
        FileKind.LAMPIRAN,
        FileKind.LOGO,
        FileKind.PRODUK,
    },
    Role.KEUANGAN: {FileKind.BUKTI},
    Role.SUPERADMIN: set(FileKind),
}

router = APIRouter(prefix="/api/v1", tags=["files"])


class Uploaded(BaseModel):
    file_id: int
    url: str | None


@router.post("/files", status_code=201)
def upload(
    user: CurrentUser,
    engine: EngineDep,
    settings: SettingsDep,
    kind: Annotated[FileKind, Form()],
    file: Annotated[UploadFile, File()],
) -> Envelope[Uploaded]:
    hit(engine, f"upload:{user.user_id}", UPLOADS_PER_DAY, 86_400)
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    with write_session(engine) as session:
        stored = files.save_upload(session, settings, user.user_id, kind, data)
    return Envelope(data=Uploaded(file_id=stored.id, url=files.media_url(settings, stored)))


def _shared_with(session: Session, file_id: int, user_id: int) -> bool:
    """Files other people attached to something this user takes part in."""
    owned_business = select(Business.id).where(Business.owner_id == user_id)
    checks = (
        exists().where(
            DisputeMessage.file_id == file_id,
            DisputeMessage.dispute_id == Dispute.id,
            Dispute.order_id == Order.id,
            or_(Order.buyer_id == user_id, Order.business_id.in_(owned_business)),
        ),
        exists().where(
            TicketMessage.file_id == file_id,
            TicketMessage.ticket_id == Ticket.id,
            Ticket.user_id == user_id,
        ),
        exists().where(Payout.proof_file_id == file_id, Payout.business_id.in_(owned_business)),
        exists().where(
            Refund.proof_file_id == file_id,
            Refund.order_id == Order.id,
            Order.buyer_id == user_id,
        ),
        exists().where(
            AgreementDocument.file_id == file_id,
            AgreementDocument.business_id.in_(owned_business),
        ),
    )
    return bool(session.scalar(select(or_(*checks))))


def _may_read(session: Session, stored: StoredFile, user: Principal) -> bool:
    if stored.owner_id == user.user_id:
        return True
    if user.is_admin and stored.kind in ADMIN_READABLE[Role(user.role)]:
        return True
    return _shared_with(session, stored.id, user.user_id)


@router.get("/files/{file_id}", response_class=Response)
def download(
    file_id: int,
    user: CurrentUser,
    session: Db,
    engine: EngineDep,
    settings: SettingsDep,
    ip: ClientIp,
) -> Response:
    stored = session.get(StoredFile, file_id)
    if stored is None or not _may_read(session, stored, user):
        raise not_found()
    if user.is_admin and stored.owner_id != user.user_id and stored.encrypted:
        with write_session(engine) as writer:
            audit(writer, user.user_id, "file.viewed", f"file:{file_id}", ip=ip)
    return Response(
        files.read_bytes(settings, stored),
        media_type=stored.mime,
        headers={
            "Content-Disposition": f'attachment; filename="{stored.kind}-{stored.id}"',
            "Cache-Control": "private, no-store",
        },
    )
