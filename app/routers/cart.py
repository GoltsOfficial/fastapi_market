# app/routers/cart.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.deps import get_current_user
from app.models import Product, User
from app.schemas import CartPayRequest, CartPayResponse

router = APIRouter(prefix="/cart", tags=["cart"])


@router.post("/pay", response_model=CartPayResponse)
def pay(body: CartPayRequest, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """
    1. Проверяем, что товаров достаточно.
    2. Списываем quantity.
    3. Если quantity == 0 → удаляем запись.
    4. Возвращаем итог.
    """
    total = 0
    removed = []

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

        total += product.price * item.qty
        product.quantity -= item.qty

        if product.quantity == 0:
            db.delete(product)
            removed.append(product.id)
        else:
            db.flush()

    db.commit()
    return CartPayResponse(message="Оплачено. Спасибо!", total=total, removed_products=removed)
