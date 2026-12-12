"""Cancel a show atomically; keep an email delivery record for each guest."""
import logging
import os
import smtplib
import ssl
from email.message import EmailMessage
from fastapi import HTTPException
from ..config import required
from ..db import transaction

log = logging.getLogger(__name__)

def send_notice(recipient, title, reason):
    host, user, password, sender = (required(key) for key in
        ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "SMTP_FROM"))
    message = EmailMessage()
    message["From"], message["To"] = sender, recipient
    message["Subject"] = "Ticket Desk: Show cancelled"
    message.set_content(f'The show “{title}” has been cancelled.\n\n'
                        f'Reason: {reason}\n\n'
                        'Your reservation has been cancelled. '
                        'You can still find it in My Bookings.\n')
    with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587")), timeout=8) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        smtp.login(user, password)
        smtp.send_message(message)

def cancel_show(event_id, reason):
    with transaction() as db:
        # All booking writes take this same event lock. No new booking can slip in.
        db.execute("SELECT id FROM events WHERE id=%s AND archived=FALSE FOR UPDATE", (event_id,))
        if not db.fetchone():
            raise HTTPException(404, "Show not found.")
        db.execute("SELECT reason FROM event_cancellations WHERE event_id=%s", (event_id,))
        if db.fetchone():
            raise HTTPException(409, "Show is already cancelled. Use Retry emails for pending notices.")
        db.execute("INSERT INTO event_cancellations(event_id,reason) VALUES(%s,%s)", (event_id, reason))
        db.execute("""INSERT INTO cancellation_notices(event_id,user_id)
                      SELECT DISTINCT event_id,user_id FROM bookings
                      WHERE event_id=%s AND canceled=FALSE""", (event_id,))
        db.execute("UPDATE bookings SET canceled=TRUE WHERE event_id=%s AND canceled=FALSE", (event_id,))
        cancelled = db.rowcount
        db.execute("DELETE FROM reserved_seats WHERE event_id=%s", (event_id,))
    return {"bookings_cancelled": cancelled, **send_pending(event_id)}

def send_pending(event_id):
    with transaction() as db:
        db.execute("""SELECT e.title,c.reason FROM event_cancellations c
                      JOIN events e ON e.id=c.event_id
                      WHERE c.event_id=%s AND e.archived=FALSE""", (event_id,))
        show = db.fetchone()
        if not show:
            raise HTTPException(404, "Cancelled show not found.")
        db.execute("""SELECT user_id FROM cancellation_notices
                      WHERE event_id=%s AND sent_at IS NULL ORDER BY user_id""", (event_id,))
        users = db.fetchall()
    sent = 0
    for row in users:
        with transaction() as db:
            # Lock only the notice during SMTP to prevent duplicate concurrent retries.
            keys = (event_id, row["user_id"])
            db.execute("""SELECT u.email,n.sent_at FROM cancellation_notices n JOIN users u ON u.id=n.user_id
                          WHERE n.event_id=%s AND n.user_id=%s FOR UPDATE""", keys)
            notice = db.fetchone()
            if notice["sent_at"] is not None:
                continue
            try:
                send_notice(notice["email"], show["title"], show["reason"])
            except (OSError, smtplib.SMTPException, RuntimeError, ValueError) as exc:
                log.warning("Show cancellation email still pending for event %s (%s)", event_id, type(exc).__name__)
                break
            db.execute("""UPDATE cancellation_notices SET sent_at=UTC_TIMESTAMP()
                          WHERE event_id=%s AND user_id=%s""", keys)
            sent += 1
    with transaction() as db:
        db.execute("""SELECT COUNT(*) AS pending FROM cancellation_notices
                      WHERE event_id=%s AND sent_at IS NULL""", (event_id,))
        pending = db.fetchone()["pending"]
    return {"emails_sent": sent, "emails_pending": pending}
