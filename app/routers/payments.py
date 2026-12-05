# app/routers/payments.py
"""Webhook ЮKassa и служебные эндпоинты оплаты."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Order, Product

router = APIRouter(prefix="/payments", tags=["payments"])


def _apply_success(db: Session, order: Order) -> None:
    if order.status == "succeeded":
        return
    order.status = "succeeded"
    for item in order.items:
        if item.product_id:
            product = db.query(Product).filter(Product.id == item.product_id).first()
            if product and product.quantity >= item.quantity:
                product.quantity -= item.quantity
    db.commit()


@router.post("/webhook")
async def yookassa_webhook(request: Request, db: Session = Depends(get_db)):
    """Уведомление от ЮKassa."""
    payload = await request.json()
    obj = payload.get("object") or {}
    payment_id = obj.get("id")
    status = obj.get("status")

    if not payment_id:
        return {"ok": True}

    order = (
        db.query(Order)
        .filter(Order.yookassa_payment_id == payment_id)
        .first()
    )
    if order is None:
        return {"ok": True}

    if status == "succeeded" and order.status != "succeeded":
        _apply_success(db, order)
    elif status == "canceled" and order.status == "pending":
        order.status = "canceled"
        db.commit()

    return {"ok": True, "order_id": order.id, "status": order.status}
