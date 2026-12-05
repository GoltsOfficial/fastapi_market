"""Обёртка над SDK ЮKassa."""

import uuid

from yookassa import Configuration, Payment

from app.config import settings


def _configure() -> None:
    if not settings.yookassa_secret_key:
        raise RuntimeError(
            "YOOKASSA_SECRET_KEY не задан в .env — возьми ключ в кабинете ЮKassa"
        )
    Configuration.account_id = settings.yookassa_shop_id
    Configuration.secret_key = settings.yookassa_secret_key


def create_payment(
        *,
        amount: float,
        description: str,
        return_url: str,
        metadata: dict,
) -> Payment:
    _configure()
    value = f"{amount:.2f}"
    payment = Payment.create(
        {
            "amount": {"value": value, "currency": "RUB"},
            "capture": True,
            "confirmation": {"type": "redirect", "return_url": return_url},
            "description": description[:128],
            "metadata": {str(k): str(v) for k, v in metadata.items()},
        },
        uuid.uuid4().hex,
    )
    return payment


def get_payment(payment_id: str) -> Payment:
    _configure()
    return Payment.find_one(payment_id)
