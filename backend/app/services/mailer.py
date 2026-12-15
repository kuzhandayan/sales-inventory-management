"""Sends outbox emails. Runs after each request that queues one, and on a timer for retries."""

import logging
import smtplib
from datetime import timedelta
from email.message import EmailMessage as MimeMessage

from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import SessionLocal, utc_now
from app.models import EmailMessage, EmailStatus

logger = logging.getLogger(__name__)


def send_smtp(email: EmailMessage) -> None:
    settings = get_settings()
    message = MimeMessage()
    message["From"] = settings.mail_from
    message["To"] = email.recipient
    message["Subject"] = email.subject
    message.set_content(email.body_text)
    message.add_alternative(email.body_html, subtype="html")

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
        if settings.smtp_starttls:
            smtp.starttls()
        if settings.smtp_username:
            smtp.login(settings.smtp_username, settings.smtp_password)
        smtp.send_message(message)


def deliver_due_emails() -> None:
    """Send everything that is due, one email per transaction."""
    while _deliver_next():
        pass


def _deliver_next() -> bool:
    with SessionLocal() as db:
        # SKIP LOCKED: if two workers run together they pick different emails.
        email = db.scalar(
            select(EmailMessage)
            .where(
                EmailMessage.status == EmailStatus.PENDING,
                EmailMessage.next_attempt_at <= utc_now(),
            )
            .order_by(EmailMessage.id)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        if email is None:
            return False

        email.attempts += 1
        try:
            send_smtp(email)
        except (OSError, smtplib.SMTPException) as exc:
            logger.warning("Email %s failed on attempt %s: %s", email.id, email.attempts, exc)
            email.last_error = str(exc)[:500]
            if email.attempts >= get_settings().mail_max_attempts:
                email.status = EmailStatus.FAILED
            else:  # wait 1, 2, 4, 8 minutes
                wait = timedelta(minutes=2 ** (email.attempts - 1))
                email.next_attempt_at = utc_now() + wait
        else:
            email.status = EmailStatus.SENT
            email.sent_at = utc_now()
            email.last_error = None
        db.commit()
        return True
