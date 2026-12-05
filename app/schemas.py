# app/schemas.py  (Pydantic — валидация на входе)
from pydantic import BaseModel, EmailStr, ConfigDict
from datetime import datetime


class UserCreate(BaseModel):
    email: EmailStr
    username: str
    password: str  # plain — на этом шаге хэшировать ещё не будем


class UserOut(BaseModel):
    id: int
    email: str
    username: str
    created_at: datetime

    class Config:
        from_attributes = True


# app/schemas.py  (добавляем)
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    username: str
    password: str

# ── Category ────────────────────────────────────────
class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    slug: str


# ── Product ─────────────────────────────────────────
class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    category_id: int
    name: str
    description: str
    price: int
    quantity: int
    image_url: str


class ProductIn(BaseModel):
    name: str
    description: str = ""
    price: int
    quantity: int = 0
    image_url: str = ""


class CategoryIn(BaseModel):
    name: str


# ── Cart ────────────────────────────────────────────
class CartItem(BaseModel):
    product_id: int
    qty: int = 1


class CartPayRequest(BaseModel):
    items: list[CartItem]


class CartPayResponse(BaseModel):
    message: str
    total: int
    removed_products: list[int] = []


# ── User (обновляем) ────────────────────────────────
class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    username: str
    role: str = "user"
    created_at: datetime
