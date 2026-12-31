"""Outgoing mail.

`enqueue` writes into the same transaction as the event; the jobs process delivers it.
`send_now` is for one-time codes, which are never stored.
"""

import logging
import smtplib
from email.message import EmailMessage

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import EmailOutbox

log = logging.getLogger("forbis")


def _body(text: str) -> str:
    return f"Assalamu'alaikum,\n\n{text.strip()}\n\nForbis\n"


def enqueue(session: Session, to: str, template: str, subject: str, text: str) -> None:
    session.add(EmailOutbox(to=to, template=template, subject=subject[:200], body=_body(text)))


def deliver(settings: Settings, to: str, subject: str, body: str) -> None:
    """Raises on failure. The console backend is for local development only."""
    if settings.email_backend == "console":
        log.info("EMAIL to=%s subject=%s\n%s", to, subject, body)
        return
    message = EmailMessage()
    message["From"] = settings.email_from
    message["To"] = to
    # A newline in a subject would let user content add headers.
    message["Subject"] = " ".join(subject.split())
    message["Reply-To"] = settings.contact_email if "@" in settings.contact_email else to
    message.set_content(body)
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
        smtp.starttls()
        if settings.smtp_user:
            smtp.login(settings.smtp_user, settings.smtp_password.get_secret_value())
        smtp.send_message(message)


def send_now(settings: Settings, to: str, subject: str, text: str) -> None:
    deliver(settings, to, subject, _body(text))
