import os
import smtplib
import ssl
from email.message import EmailMessage
from ..config import required

def send_code(recipient, code):
    host, user, password, sender = [required(key) for key in
        ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "SMTP_FROM")]
    message = EmailMessage()
    message["From"], message["To"] = sender, recipient
    message["Subject"] = "Ticket Desk sign-in code"
    message.set_content(f"Your Ticket Desk code is {code}. It expires in 5 minutes.")
    with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587")), timeout=10) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        smtp.login(user, password)
        smtp.send_message(message)
