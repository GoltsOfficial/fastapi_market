# app/routers/catalog.py
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func

from app.database import get_db
from app.models import Category, Product, Review
from app.schemas import CategoryOut, ProductOut

router = APIRouter(tags=["catalog"])


def _ratings_map(db: Session, product_ids: list[int]) -> dict[int, tuple[float, int]]:
    if not product_ids:
        return {}
    rows = (
        db.query(
            Review.product_id,
            func.avg(Review.rating),
            func.count(Review.id),
        )
        .filter(Review.product_id.in_(product_ids), Review.is_published == 1)
        .group_by(Review.product_id)
        .all()
    )
    return {pid: (round(float(avg or 0), 1), int(cnt or 0)) for pid, avg, cnt in rows}


def _product_out(p: Product, avg: float = 0, count: int = 0) -> dict:
    return {
        "id": p.id,
        "category_id": p.category_id,
        "name": p.name,
        "description": p.description,
        "price": p.price,
        "quantity": p.quantity,
        "image_url": p.image_url,
        "discount_percent": p.discount_percent or 0,
        "final_price": p.final_price,
        "avg_rating": avg,
        "reviews_count": count,
    }


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db)):
    return db.query(Category).order_by(Category.name).all()


@router.get("/categories/{slug}/products", response_model=list[ProductOut])
def products_in_category(slug: str, db: Session = Depends(get_db)):
    cat = db.query(Category).filter(Category.slug == slug).first()
    if not cat:
        raise HTTPException(404, "Категория не найдена")
    products = (
        db.query(Product)
        .filter(Product.category_id == cat.id, Product.quantity > 0)
        .all()
    )
    ratings = _ratings_map(db, [p.id for p in products])
    return [
        _product_out(p, *ratings.get(p.id, (0.0, 0)))
        for p in products
    ]


@router.get("/products/{product_id}", response_model=ProductOut)
def get_product(product_id: int, db: Session = Depends(get_db)):
    p = db.query(Product).filter(Product.id == product_id).first()
    if not p:
        raise HTTPException(404, "Товар не найден")
    ratings = _ratings_map(db, [p.id])
    return _product_out(p, *ratings.get(p.id, (0.0, 0)))


@router.get("/products", response_model=list[ProductOut])
def list_products(
        q: str | None = None,
        category_id: int | None = None,
        db: Session = Depends(get_db),
):
    query = db.query(Product).filter(Product.quantity > 0)
    if category_id:
        query = query.filter(Product.category_id == category_id)
    if q:
        query = query.filter(Product.name.ilike(f"%{q}%"))
    products = query.order_by(Product.id.desc()).all()
    ratings = _ratings_map(db, [p.id for p in products])
    return [_product_out(p, *ratings.get(p.id, (0.0, 0))) for p in products]
