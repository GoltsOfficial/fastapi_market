# app/routers/cart.py
import os

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, get_admin
from app.models import Product, User, Order, OrderItem, DELIVERY_STATUSES
from app.schemas import CartPayRequest, CartPayResponse, OrderOut, OrderDeliveryUpdate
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
    if not body.items:
        raise HTTPException(400, "Корзина пуста")

    lines: list[tuple[Product, int, int]] = []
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
        delivery_status="awaiting",
        shipping_address=body.shipping_address or "",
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

    if USE_YOOKASSA:
        return_url = f"{PUBLIC_BASE_URL.rstrip('/')}/static/payment_return.html?order_id={order.id}"
        try:
            payment = create_payment(
                amount=total / 100.0,
                description=f"Заказ #{order.id} — Market",
                return_url=return_url,
                metadata={"order_id": order.id, "user_id": current_user.id},
            )
        except Exception as exc:
            order.status = "canceled"
            order.delivery_status = "canceled"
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

    for product, qty, _ in lines:
        product.quantity -= qty
        db.flush()

    order.status = "succeeded"
    order.delivery_status = "packing"  # после оплаты сразу в сборку
    db.commit()

    return CartPayResponse(
        message="Оплачено. Заказ передан в сборку.",
        total=total,
        order_id=order.id,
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

    if order.status == "pending" and order.yookassa_payment_id and USE_YOOKASSA:
        try:
            payment = get_payment(order.yookassa_payment_id)
            if payment.status == "succeeded":
                _apply_success(db, order)
            elif payment.status == "canceled":
                order.status = "canceled"
                order.delivery_status = "canceled"
                db.commit()
        except Exception:
            pass

    return order


@router.patch("/orders/{order_id}/delivery", response_model=OrderOut)
def update_delivery(
        order_id: int,
        body: OrderDeliveryUpdate,
        db: Session = Depends(get_db),
        _: User = Depends(get_admin),
):
    """Админ: сменить статус доставки / трек / адрес."""
    if body.delivery_status not in DELIVERY_STATUSES:
        raise HTTPException(
            400,
            f"Недопустимый статус. Допустимы: {', '.join(DELIVERY_STATUSES)}",
        )
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(404, "Заказ не найден")

    order.delivery_status = body.delivery_status
    if body.tracking_number is not None:
        order.tracking_number = body.tracking_number
    if body.delivery_comment is not None:
        order.delivery_comment = body.delivery_comment
    if body.shipping_address is not None:
        order.shipping_address = body.shipping_address
    db.commit()
    db.refresh(order)
    return order


def _apply_success(db: Session, order: Order) -> None:
    if order.status == "succeeded":
        return
    order.status = "succeeded"
    if order.delivery_status == "awaiting":
        order.delivery_status = "packing"
    for item in order.items:
        if item.product_id:
            product = db.query(Product).filter(Product.id == item.product_id).first()
            if product and product.quantity >= item.quantity:
                product.quantity -= item.quantity
    db.commit()
