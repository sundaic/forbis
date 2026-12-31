"""Uploads. Images are re-encoded (which strips EXIF); private kinds are encrypted at rest."""

import io
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy.orm import Session

from app.core import crypto
from app.core.config import Settings
from app.core.constants import MAX_IMAGE_PIXELS, MAX_UPLOAD_BYTES
from app.core.enums import PUBLIC_FILE_KINDS, FileKind
from app.core.errors import AppError, invalid
from app.models import StoredFile

PDF_KINDS = frozenset({FileKind.BUKTI, FileKind.LAMPIRAN})
MAX_SIDE = 1600


def _reencode(data: bytes) -> bytes:
    try:
        with Image.open(io.BytesIO(data), formats=("JPEG", "PNG", "WEBP")) as image:
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise invalid("file", "Resolusi gambar terlalu besar")
            upright = ImageOps.exif_transpose(image)
            upright.thumbnail((MAX_SIDE, MAX_SIDE))
            output = io.BytesIO()
            mode = "RGBA" if "A" in upright.mode else "RGB"
            upright.convert(mode).save(output, "WEBP", quality=80)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise invalid("file", "File harus berupa gambar JPEG, PNG, atau WebP") from error
    return output.getvalue()


def save_upload(
    session: Session, settings: Settings, owner_id: int, kind: FileKind, data: bytes
) -> StoredFile:
    if len(data) > MAX_UPLOAD_BYTES:
        raise AppError(413, "FILE_TOO_LARGE", "Ukuran file maksimal 5 MB")
    if data.startswith(b"%PDF-"):
        if kind not in PDF_KINDS:
            raise invalid("file", "Jenis berkas ini harus berupa gambar")
        content, mime, suffix = data, "application/pdf", "pdf"
    else:
        content, mime, suffix = _reencode(data), "image/webp", "webp"

    public = kind in PUBLIC_FILE_KINDS
    name = f"{kind}/{uuid4().hex}.{suffix}" + ("" if public else ".enc")
    target = (settings.media_dir if public else settings.private_dir) / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content if public else crypto.encrypt(settings, content))

    stored = StoredFile(
        owner_id=owner_id,
        kind=kind,
        path=name,
        mime=mime,
        size=len(content),
        sha256=crypto.sha256_hex(content),
        encrypted=not public,
    )
    session.add(stored)
    session.flush()
    return stored


def disk_path(settings: Settings, stored: StoredFile) -> Path:
    return (settings.private_dir if stored.encrypted else settings.media_dir) / stored.path


def read_bytes(settings: Settings, stored: StoredFile) -> bytes:
    data = disk_path(settings, stored).read_bytes()
    return crypto.decrypt(settings, data) if stored.encrypted else data


def media_url(settings: Settings, stored: StoredFile | None) -> str | None:
    """Absolute URL (mobile clients have no base URL). Public files only."""
    if stored is None or stored.encrypted:
        return None
    return f"{settings.public_base_url.rstrip('/')}/media/{stored.path}"


def require_own_file(
    session: Session, file_id: int, owner_id: int, kind: FileKind, field: str = "file_id"
) -> StoredFile:
    """A file can only be attached by the person who uploaded it, as the kind it was uploaded as."""
    stored = session.get(StoredFile, file_id)
    if stored is None or stored.owner_id != owner_id or stored.kind != kind:
        raise invalid(field, "Berkas tidak ditemukan")
    return stored
