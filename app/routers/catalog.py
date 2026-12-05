# app/routers/catalog.py
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Category, Product
from app.schemas import CategoryOut, ProductOut

router = APIRouter(tags=["catalog"])


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db)):
    """Все категории, отсортированные по имени — равноудалённо на главной."""
    return db.query(Category).order_by(Category.name).all()


@router.get("/categories/{slug}/products", response_model=list[ProductOut])
def products_in_category(slug: str, db: Session = Depends(get_db)):
    cat = db.query(Category).filter(Category.slug == slug).first()
    if not cat:
        raise HTTPException(404, "Категория не найдена")
    # Только товары с quantity > 0 (есть в наличии)
    return db.query(Product).filter(
        Product.category_id == cat.id,
        Product.quantity > 0,
    ).all()
