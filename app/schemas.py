# app/schemas.py
from pydantic import BaseModel, EmailStr, ConfigDict, Field
from datetime import datetime
from typing import Optional


class UserCreate(BaseModel):
    email: EmailStr
    username: str
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    username: str
    role: str = "user"
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    username: str
    password: str


class PasswordForgot(BaseModel):
    email: EmailStr


class PasswordReset(BaseModel):
    token: str
    new_password: str = Field(min_length=6)
    password_confirm: str = Field(min_length=6)


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    slug: str


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    category_id: int
    name: str
    description: str
    price: int
    quantity: int
    image_url: str
    discount_percent: int = 0
    final_price: int = 0


class ProductIn(BaseModel):
    name: str
    description: str = ""
    price: int
    quantity: int = 0
    image_url: str = ""
    discount_percent: int = Field(default=0, ge=0, le=100)


class CategoryIn(BaseModel):
    name: str


class CartItem(BaseModel):
    product_id: int
    qty: int = 1


class CartPayRequest(BaseModel):
    items: list[CartItem]


class CartPayResponse(BaseModel):
    message: str
    total: int
    removed_products: list[int] = []
