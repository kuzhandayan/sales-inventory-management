import smtplib
from datetime import timedelta

from sqlalchemy import select

from app.core.database import utc_now
from app.models import EmailMessage, EmailStatus
from app.services import mailer


def test_mail_server_down_does_not_affect_the_order_and_is_retried(
    login, order_body, db, monkeypatch
):
    sent = []

    def broken(_):
        raise smtplib.SMTPServerDisconnected("mail server is down")

    monkeypatch.setattr(mailer, "send_smtp", broken)
    order = login("sales").post("/api/orders", json=order_body(50))
    assert order.status_code == 201

    emails = db.scalars(select(EmailMessage)).all()
    assert {(e.status, e.attempts) for e in emails} == {(EmailStatus.PENDING, 1)}
    assert emails[0].next_attempt_at > utc_now()

    for email in emails:  # pretend the wait is over and the server is back
        email.next_attempt_at = utc_now() - timedelta(seconds=1)
    db.commit()
    monkeypatch.setattr(mailer, "send_smtp", lambda email: sent.append(email.recipient))
    mailer.deliver_due_emails()

    db.expire_all()
    assert len(sent) == 2
    assert {e.status for e in db.scalars(select(EmailMessage))} == {EmailStatus.SENT}


def test_gives_up_after_the_last_attempt(login, order_body, db, monkeypatch):
    def broken(_):
        raise OSError("no route to host")

    monkeypatch.setattr(mailer, "send_smtp", broken)
    login("sales").post("/api/orders", json=order_body(50))
    for _ in range(4):
        for email in db.scalars(select(EmailMessage)):
            email.next_attempt_at = utc_now() - timedelta(seconds=1)
        db.commit()
        mailer.deliver_due_emails()
        db.expire_all()

    assert {(e.status, e.attempts) for e in db.scalars(select(EmailMessage))} == {
        (EmailStatus.FAILED, 5)
    }


def test_user_text_is_escaped_in_html_email(login, order_body, outbox):
    body = order_body(50) | {"notes": "<script>alert(1)</script>"}
    login("sales").post("/api/orders", json=body)
    assert "<script>" not in outbox[0].body_html
