"""Partnership agreement: numbering, rendering (HTML and PDF) and signatures."""

import html
import re
from typing import Literal

from fpdf import FPDF, XPos, YPos
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.business.schemas import SignatureOut
from app.core.enums import Party
from app.core.time import WIB
from app.models import AgreementSignature, AgreementVersion

BOLD = re.compile(r"\*\*(.+?)\*\*")
NUMBERED = re.compile(r"^\d+\.\s+(.*)$")
# The PDF core fonts only know latin-1.
TYPOGRAPHY = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u2026": "...",
        "\u2022": "-",
    }
)


def content_for(version: AgreementVersion, business_id: int | None) -> str:
    number = "-" if business_id is None else f"FRB/{version.version}/{business_id}"
    return version.content.replace("{{AGREEMENT_NUMBER}}", number)


def to_html(markdown: str) -> str:
    """Only the constructs the agreement uses: headings, numbered lists, bold, paragraphs."""
    parts: list[str] = []
    in_list = False
    for line in markdown.splitlines():
        text = line.strip()
        item = NUMBERED.match(text)
        if in_list and not item:
            parts.append("</ol>")
            in_list = False
        if not text:
            continue
        if item:
            if not in_list:
                parts.append("<ol>")
                in_list = True
            tag, text = "li", item.group(1)
        elif text.startswith("#"):
            level = len(text) - len(text.lstrip("#"))
            tag, text = f"h{min(level, 6)}", text.lstrip("# ")
        else:
            tag = "p"
        body = BOLD.sub(r"<strong>\1</strong>", html.escape(text))
        parts.append(f"<{tag}>{body}</{tag}>")
    if in_list:
        parts.append("</ol>")
    return "\n".join(parts)


def _latin1(text: str) -> str:
    return text.translate(TYPOGRAPHY).encode("latin-1", "replace").decode("latin-1")


def signatures_of(session: Session, version_id: int, business_id: int) -> list[AgreementSignature]:
    return list(
        session.scalars(
            select(AgreementSignature)
            .where(
                AgreementSignature.version_id == version_id,
                AgreementSignature.business_id == business_id,
            )
            .order_by(AgreementSignature.id)
        )
    )


def signature_out(signature: AgreementSignature) -> SignatureOut:
    return SignatureOut(
        party=signature.party,
        signed_name=signature.signed_name,
        signed_at=signature.created_at,
    )


def to_pdf(version: AgreementVersion, business_id: int, signed: list[AgreementSignature]) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()

    def write(
        text: str, style: Literal["", "B"] = "", size: int = 10, markdown: bool = False
    ) -> None:
        pdf.set_font("helvetica", style, size)
        pdf.multi_cell(
            0, 5.5, _latin1(text), markdown=markdown, new_x=XPos.LMARGIN, new_y=YPos.NEXT
        )

    for line in content_for(version, business_id).splitlines():
        if not line.strip():
            pdf.ln(3)
        elif line.startswith("#"):
            write(line.lstrip("# "), "B", 12)
        else:
            write(line, markdown=True)

    pdf.ln(6)
    write("Tanda tangan elektronik (tidak tersertifikasi)", "B")
    for signature in signed:
        side = "Mitra" if signature.party == Party.SELLER else "Forbis"
        when = signature.created_at.astimezone(WIB).strftime("%d-%m-%Y %H:%M:%S")
        write(f"{side}: {signature.signed_name}, {when} WIB")
    if not signed:
        write("Belum ditandatangani.")
    write(f"SHA-256 naskah versi {version.version}: {version.sha256}", size=8)
    return bytes(pdf.output())
