# app/routers/cart.py
import os

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Product, User, Order, OrderItem
from app.schemas import CartPayRequest, CartPayResponse, BuyResponse, OrderOut
from app.yookassa_client import create_payment, get_payment

router = APIRouter(prefix="/cart", tags=["cart"])

PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "http://localhost:8000")
USE_YOOKASSA = bool(os.getenv("YOOKASSA_SECRET_KEY", ""))


@router.post("/pay", response_model=CartPayResponse)
def pay(
        body: CartPayRequest,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user),
):
    """
    Оплата корзины:
    1. Проверяем остатки.
    2. Считаем сумму по final_price * qty (с учётом скидок).
    3. Создаём Order + OrderItem.
    4. Если настроен ЮKassa — создаём платёж и возвращаем confirmation_url.
       Иначе (dev) сразу списываем склад и помечаем succeeded.
    """
    if not body.items:
        raise HTTPException(400, "Корзина пуста")

    lines: list[tuple[Product, int, int]] = []  # product, qty, unit_price
    total = 0

    for item in body.items:
        if item.qty < 1:
            raise HTTPException(400, f"Некорректное количество для товара {item.product_id}")

        product = db.query(Product).filter(Product.id == item.product_id).first()
        if not product:
            raise HTTPException(404, f"Товар {item.product_id} не найден")
        if product.quantity < item.qty:
            raise HTTPException(
                409,
                f"Недостаточно '{product.name}': на складе {product.quantity}, заказано {item.qty}",
            )

        unit = product.final_price
        total += unit * item.qty
        lines.append((product, item.qty, unit))

    order = Order(
        user_id=current_user.id,
        total_amount=total,
        status="pending",
    )
    db.add(order)
    db.flush()

    for product, qty, unit in lines:
        db.add(
            OrderItem(
                order_id=order.id,
                product_id=product.id,
                product_name=product.name,
                unit_price=unit,
                quantity=qty,
                discount_percent=product.discount_percent or 0,
            )
        )

    db.commit()
    db.refresh(order)

    # ── ЮKassa ──────────────────────────────────────
    if USE_YOOKASSA:
        return_url = f"{PUBLIC_BASE_URL.rstrip('/')}/static/payment_return.html?order_id={order.id}"
        try:
            payment = create_payment(
                amount=total / 100.0,
                description=f"Заказ #{order.id} — Market",
                return_url=return_url,
                metadata={
                    "order_id": order.id,
                    "user_id": current_user.id,
                },
            )
        except Exception as exc:
            order.status = "canceled"
            db.commit()
            raise HTTPException(status_code=502, detail=f"YooKassa error: {exc}") from exc

        order.yookassa_payment_id = payment.id
        db.commit()

        confirmation_url = payment.confirmation.confirmation_url
        if not confirmation_url:
            raise HTTPException(status_code=502, detail="No confirmation_url from YooKassa")

        return CartPayResponse(
            message="Перейдите по ссылке для оплаты",
            total=total,
            order_id=order.id,
            confirmation_url=confirmation_url,
        )

    # ── Dev-режим без ЮKassa: сразу успех ───────────
    removed = []
    for product, qty, _ in lines:
        product.quantity -= qty
        if product.quantity == 0:
            # не удаляем товар, просто обнуляем (для истории заказов)
            pass
        db.flush()

    order.status = "succeeded"
    db.commit()

    return CartPayResponse(
        message="Оплачено (dev-режим без ЮKassa). Спасибо!",
        total=total,
        order_id=order.id,
        removed_products=removed,
    )


@router.get("/orders", response_model=list[OrderOut])
def my_orders(
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user),
):
    return (
        db.query(Order)
        .filter(Order.user_id == current_user.id)
        .order_by(Order.id.desc())
        .all()
    )


@router.get("/orders/{order_id}", response_model=OrderOut)
def get_order(
        order_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user),
):
    order = db.query(Order).filter(Order.id == order_id).first()
    if order is None:
        raise HTTPException(404, "Заказ не найден")
    if order.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(404, "Заказ не найден")

    # Подтянуть статус из ЮKassa, если pending
    if order.status == "pending" and order.yookassa_payment_id and USE_YOOKASSA:
        try:
            payment = get_payment(order.yookassa_payment_id)
            if payment.status == "succeeded":
                _apply_success(db, order)
            elif payment.status == "canceled":
                order.status = "canceled"
                db.commit()
        except Exception:
            pass

    return order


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
