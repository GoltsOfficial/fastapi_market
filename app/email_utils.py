"""
Отправка писем.

Если SMTP_HOST не задан — пишем ссылку в лог (удобно для разработки).
"""

import logging
import smtplib
from email.message import EmailMessage
import os

logger = logging.getLogger("fastapi_market.email")

SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM = os.getenv("SMTP_FROM", "noreply@example.com")
SMTP_USE_TLS = os.getenv("SMTP_USE_TLS", "true").lower() in ("1", "true", "yes")


def send_email(to: str, subject: str, body: str) -> None:
    """Отправить текстовое письмо или залогировать его."""
    if not SMTP_HOST:
        logger.warning(
            "SMTP не настроен — письмо не отправлено.\nTo: %s\nSubject: %s\n\n%s",
            to,
            subject,
            body,
        )
        print(f"\n=== EMAIL (SMTP off) ===\nTo: {to}\nSubject: {subject}\n\n{body}\n=======================\n")
        return

    msg = EmailMessage()
    msg["From"] = SMTP_FROM
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        if SMTP_USE_TLS:
            server.starttls()
        if SMTP_USER:
            server.login(SMTP_USER, SMTP_PASSWORD)
        server.send_message(msg)
