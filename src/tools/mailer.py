from __future__ import annotations

import os
import smtplib
from email.message import EmailMessage

def send_email(to_email: str, subject: str, body: str):
    host = os.getenv("SMTP_HOST")
    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASS")
    from_ = os.getenv("EMAIL_FROM", user)

    if not all([host, port, user, password, from_]):
        raise RuntimeError("SMTP env vars missing. Check .env (SMTP_HOST/PORT/USER/PASS/EMAIL_FROM).")

    msg = EmailMessage()
    msg["From"] = from_
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP(host, port) as s:
        s.starttls()
        s.login(user, password)
        s.send_message(msg)
