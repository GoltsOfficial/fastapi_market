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
    avg_rating: float = 0
    reviews_count: int = 0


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
    shipping_address: str = ""


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    product_id: int | None
    product_name: str
    unit_price: int
    quantity: int
    discount_percent: int


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    total_amount: int
    status: str
    delivery_status: str = "awaiting"
    shipping_address: str = ""
    tracking_number: str = ""
    delivery_comment: str = ""
    yookassa_payment_id: str | None
    created_at: datetime
    items: list[OrderItemOut] = []


class OrderDeliveryUpdate(BaseModel):
    delivery_status: str
    tracking_number: Optional[str] = None
    delivery_comment: Optional[str] = None
    shipping_address: Optional[str] = None


class BuyResponse(BaseModel):
    order_id: int
    confirmation_url: str
    total_amount: int


class CartPayResponse(BaseModel):
    message: str
    total: int
    removed_products: list[int] = []
    order_id: int | None = None
    confirmation_url: str | None = None


class ReviewIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    text: str = ""


class ReviewOut(BaseModel):
    id: int
    product_id: int
    user_id: int
    username: str = ""
    rating: int
    text: str
    is_published: bool = True
    created_at: datetime


class ReviewAdminUpdate(BaseModel):
    is_published: Optional[bool] = None
    text: Optional[str] = None
    rating: Optional[int] = Field(default=None, ge=1, le=5)
