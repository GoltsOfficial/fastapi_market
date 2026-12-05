"""Отправка писем. Без SMTP_HOST — ссылка в лог."""

import logging
import smtplib
from email.message import EmailMessage

from app.config import settings

logger = logging.getLogger("fastapi_market.email")


def send_email(to: str, subject: str, body: str) -> None:
    if not settings.smtp_host:
        logger.warning(
            "SMTP не настроен — письмо не отправлено.\nTo: %s\nSubject: %s\n\n%s",
            to, subject, body,
        )
        print(
            f"\n=== EMAIL (SMTP off) ===\nTo: {to}\nSubject: {subject}\n\n{body}\n=======================\n"
        )
        return

    msg = EmailMessage()
    msg["From"] = settings.smtp_from
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
        if settings.smtp_use_tls:
            server.starttls()
        if settings.smtp_user:
            server.login(settings.smtp_user, settings.smtp_password)
        server.send_message(msg)
