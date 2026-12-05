# app/routers/auth.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import SessionLocal, get_db
from app.models import User
from app.schemas import UserCreate, UserOut, LoginRequest, Token
from app.security import (hash_password, verify_password,
                          create_access_token, get_current_user)
from pydantic import BaseModel, EmailStr, Field
from typing import Optional

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=201)
def register(data: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(409, "Email already registered")
    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(409, "Username already taken")

    user = User(
        email=data.email,
        username=data.username,
        hashed_password=hash_password(data.password),  # ← теперь хэш
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


# app/routers/auth.py  (добавляем)
from app.security import verify_password, create_access_token


@router.post("/login", response_model=Token)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == data.username).first()
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token({"sub": user.username})
    return Token(access_token=token)


# ── схема тела запроса ─────────────────────────────
class UserUpdate(BaseModel):
    username: Optional[str] = Field(None, min_length=3)
    email: Optional[EmailStr] = None
    new_password: Optional[str] = Field(None, min_length=6)


# ── маршрут ────────────────────────────────────────
@router.put("/me", response_model=UserOut)
def update_me(
        data: UserUpdate,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
):
    # проверка уникальности username
    if data.username and data.username != current_user.username:
        exists = db.query(User).filter(User.username == data.username).first()
        if exists:
            raise HTTPException(status_code=400, detail="Username уже занят")
        current_user.username = data.username

    # проверка уникальности email
    if data.email and data.email != current_user.email:
        exists = db.query(User).filter(User.email == data.email).first()
        if exists:
            raise HTTPException(status_code=400, detail="Email уже занят")
        current_user.email = data.email

    # смена пароля (не забудьте про хеширование!)
    if data.new_password:
        current_user.hashed_password = hash_password(data.new_password)  # ваша функция

    db.commit()
    db.refresh(current_user)
    return current_user
