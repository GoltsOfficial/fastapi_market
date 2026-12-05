# app/routers/reviews.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func

from app.database import get_db
from app.deps import get_current_user, get_admin
from app.models import Review, Product, User, Order, OrderItem
from app.schemas import ReviewIn, ReviewOut, ReviewAdminUpdate

router = APIRouter(tags=["reviews"])


def _review_out(r: Review) -> dict:
    return {
        "id": r.id,
        "product_id": r.product_id,
        "user_id": r.user_id,
        "username": r.user.username if r.user else "",
        "rating": r.rating,
        "text": r.text,
        "is_published": bool(r.is_published),
        "created_at": r.created_at,
    }


@router.get("/products/{product_id}/reviews", response_model=list[ReviewOut])
def list_reviews(product_id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(404, "Товар не найден")
    rows = (
        db.query(Review)
        .options(joinedload(Review.user))
        .filter(Review.product_id == product_id, Review.is_published == 1)
        .order_by(Review.id.desc())
        .all()
    )
    return [_review_out(r) for r in rows]


@router.get("/products/{product_id}/rating")
def product_rating(product_id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(404, "Товар не найден")
    stats = (
        db.query(func.avg(Review.rating), func.count(Review.id))
        .filter(Review.product_id == product_id, Review.is_published == 1)
        .one()
    )
    avg, count = stats
    return {
        "product_id": product_id,
        "avg_rating": round(float(avg or 0), 1),
        "reviews_count": int(count or 0),
    }


@router.post("/products/{product_id}/reviews", response_model=ReviewOut, status_code=201)
def create_review(
        product_id: int,
        body: ReviewIn,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user),
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(404, "Товар не найден")

    if body.rating < 1 or body.rating > 5:
        raise HTTPException(400, "Оценка от 1 до 5")

    exists = (
        db.query(Review)
        .filter(Review.product_id == product_id, Review.user_id == current_user.id)
        .first()
    )
    if exists:
        raise HTTPException(409, "Вы уже оставляли отзыв на этот товар")

    # опционально: только купившие могут писать
    bought = (
        db.query(OrderItem)
        .join(Order)
        .filter(
            Order.user_id == current_user.id,
            Order.status == "succeeded",
            OrderItem.product_id == product_id,
        )
        .first()
    )
    if not bought and current_user.role != "admin":
        raise HTTPException(403, "Отзыв можно оставить только после покупки")

    review = Review(
        product_id=product_id,
        user_id=current_user.id,
        rating=body.rating,
        text=body.text or "",
        is_published=1,
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    review.user = current_user
    return _review_out(review)


@router.delete("/reviews/{review_id}", status_code=204)
def delete_review(
        review_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user),
):
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise HTTPException(404)
    if review.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(403, "Нельзя удалить чужой отзыв")
    db.delete(review)
    db.commit()


@router.patch("/admin/reviews/{review_id}", response_model=ReviewOut)
def admin_update_review(
        review_id: int,
        body: ReviewAdminUpdate,
        db: Session = Depends(get_db),
        _: User = Depends(get_admin),
):
    review = (
        db.query(Review)
        .options(joinedload(Review.user))
        .filter(Review.id == review_id)
        .first()
    )
    if not review:
        raise HTTPException(404)
    if body.is_published is not None:
        review.is_published = 1 if body.is_published else 0
    if body.text is not None:
        review.text = body.text
    if body.rating is not None:
        if body.rating < 1 or body.rating > 5:
            raise HTTPException(400, "Оценка от 1 до 5")
        review.rating = body.rating
    db.commit()
    db.refresh(review)
    return _review_out(review)
