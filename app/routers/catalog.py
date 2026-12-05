# app/routers/catalog.py
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Category, Product
from app.schemas import CategoryOut, ProductOut

router = APIRouter(tags=["catalog"])


def _product_out(p: Product) -> dict:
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
    }


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db)):
    """Все категории, отсортированные по имени."""
    return db.query(Category).order_by(Category.name).all()


@router.get("/categories/{slug}/products", response_model=list[ProductOut])
def products_in_category(slug: str, db: Session = Depends(get_db)):
    cat = db.query(Category).filter(Category.slug == slug).first()
    if not cat:
        raise HTTPException(404, "Категория не найдена")
    products = db.query(Product).filter(
        Product.category_id == cat.id,
        Product.quantity > 0,
    ).all()
    return [_product_out(p) for p in products]


@router.get("/products/{product_id}", response_model=ProductOut)
def get_product(product_id: int, db: Session = Depends(get_db)):
    p = db.query(Product).filter(Product.id == product_id).first()
    if not p:
        raise HTTPException(404, "Товар не найден")
    return _product_out(p)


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
    return [_product_out(p) for p in query.order_by(Product.id.desc()).all()]
