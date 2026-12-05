"""
Обёртка над официальным SDK ЮKassa.
Формат взят из fastapi_with_payment.

Документация: https://yookassa.ru/developers/api
Создаём платёж → confirmation.confirmation_url → редирект пользователя.
"""

import os
import uuid

from yookassa import Configuration, Payment

YOOKASSA_SHOP_ID = os.getenv("YOOKASSA_SHOP_ID", "1544965")
YOOKASSA_SECRET_KEY = os.getenv("YOOKASSA_SECRET_KEY", "")


def _configure() -> None:
    if not YOOKASSA_SECRET_KEY:
        raise RuntimeError(
            "YOOKASSA_SECRET_KEY не задан в .env — возьми ключ в кабинете ЮKassa"
        )
    Configuration.account_id = YOOKASSA_SHOP_ID
    Configuration.secret_key = YOOKASSA_SECRET_KEY


def create_payment(
        *,
        amount: float,
        description: str,
        return_url: str,
        metadata: dict,
) -> Payment:
    """Создать платёж в ЮKassa. amount — в рублях."""
    _configure()

    value = f"{amount:.2f}"

    payment = Payment.create(
        {
            "amount": {"value": value, "currency": "RUB"},
            "capture": True,
            "confirmation": {
                "type": "redirect",
                "return_url": return_url,
            },
            "description": description[:128],
            "metadata": {str(k): str(v) for k, v in metadata.items()},
        },
        uuid.uuid4().hex,
    )
    return payment


def get_payment(payment_id: str) -> Payment:
    _configure()
    return Payment.find_one(payment_id)
