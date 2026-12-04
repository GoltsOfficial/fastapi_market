# app/schemas.py  (Pydantic — валидация на входе)
from pydantic import BaseModel, EmailStr


class UserCreate(BaseModel):
    email: EmailStr
    username: str
    password: str  # plain — на этом шаге хэшировать ещё не будем


class UserOut(BaseModel):
    id: int
    email: str
    username: str
    created_at: str

    class Config:
        from_attributes = True
