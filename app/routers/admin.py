# app/routers/admin.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.deps import get_admin
from app.models import Category, Product, User
from app.schemas import CategoryIn, CategoryOut, ProductIn, ProductOut

router = APIRouter(prefix="/admin", tags=["admin"])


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


# ── Категории ───────────────────────────────────────
@router.post("/categories", response_model=CategoryOut, status_code=201)
def create_cat(body: CategoryIn, db: Session = Depends(get_db), _: User = Depends(get_admin)):
    slug = body.name.lower().replace(" ", "-")
    if db.query(Category).filter(Category.slug == slug).first():
        raise HTTPException(409, "Категория уже есть")
    cat = Category(name=body.name, slug=slug)
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


@router.delete("/categories/{id}", status_code=204)
def delete_cat(id: int, db: Session = Depends(get_db), _: User = Depends(get_admin)):
    cat = db.query(Category).filter(Category.id == id).first()
    if not cat:
        raise HTTPException(404)
    db.delete(cat)
    db.commit()


@router.put("/categories/{id}", response_model=CategoryOut)
def update_cat(id: int, body: CategoryIn, db: Session = Depends(get_db), _: User = Depends(get_admin)):
    cat = db.query(Category).filter(Category.id == id).first()
    if not cat:
        raise HTTPException(404)
    cat.name = body.name
    cat.slug = body.name.lower().replace(" ", "-")
    db.commit()
    db.refresh(cat)
    return cat


# ── Товары ──────────────────────────────────────────
@router.post("/products", response_model=ProductOut, status_code=201)
def create_product(
        category_id: int,
        body: ProductIn,
        db: Session = Depends(get_db),
        _: User = Depends(get_admin),
):
    cat = db.query(Category).filter(Category.id == category_id).first()
    if not cat:
        raise HTTPException(404, "Категория не найдена")
    p = Product(category_id=category_id, **body.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    return _product_out(p)


@router.put("/products/{id}", response_model=ProductOut)
def update_product(
        id: int,
        body: ProductIn,
        db: Session = Depends(get_db),
        _: User = Depends(get_admin),
):
    p = db.query(Product).filter(Product.id == id).first()
    if not p:
        raise HTTPException(404)
    for k, v in body.model_dump().items():
        setattr(p, k, v)
    db.commit()
    db.refresh(p)
    return _product_out(p)


@router.delete("/products/{id}", status_code=204)
def delete_product(id: int, db: Session = Depends(get_db), _: User = Depends(get_admin)):
    p = db.query(Product).filter(Product.id == id).first()
    if not p:
        raise HTTPException(404)
    db.delete(p)
    db.commit()


@router.get("/products", response_model=list[ProductOut])
def list_all_products(db: Session = Depends(get_db), _: User = Depends(get_admin)):
    return [_product_out(p) for p in db.query(Product).all()]
