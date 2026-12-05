# app/routers/auth.py
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr, Field
from typing import Optional

from app.database import get_db
from app.models import User
from app.schemas import (
    UserCreate,
    UserOut,
    LoginRequest,
    Token,
    PasswordForgot,
    PasswordReset,
)
from app.security import hash_password, verify_password, create_access_token, get_current_user
from app.email_utils import send_email
import os

router = APIRouter(prefix="/auth", tags=["auth"])

PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "http://localhost:8000")


@router.post("/register", response_model=UserOut, status_code=201)
def register(data: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(409, "Email already registered")
    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(409, "Username already taken")

    user = User(
        email=data.email,
        username=data.username,
        hashed_password=hash_password(data.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == data.username).first()
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token({"sub": user.username})
    return Token(access_token=token)


class UserUpdate(BaseModel):
    username: Optional[str] = Field(None, min_length=3)
    email: Optional[EmailStr] = None
    new_password: Optional[str] = Field(None, min_length=6)


@router.put("/me", response_model=UserOut)
def update_me(
        data: UserUpdate,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
):
    if data.username and data.username != current_user.username:
        exists = db.query(User).filter(User.username == data.username).first()
        if exists:
            raise HTTPException(status_code=400, detail="Username уже занят")
        current_user.username = data.username

    if data.email and data.email != current_user.email:
        exists = db.query(User).filter(User.email == data.email).first()
        if exists:
            raise HTTPException(status_code=400, detail="Email уже занят")
        current_user.email = data.email

    if data.new_password:
        current_user.hashed_password = hash_password(data.new_password)

    db.commit()
    db.refresh(current_user)
    return current_user


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user


@router.post("/forgot-password")
def forgot_password(payload: PasswordForgot, db: Session = Depends(get_db)):
    """Запросить сброс пароля — письмо со ссылкой (или лог, если SMTP не настроен)."""
    user = db.query(User).filter(User.email == payload.email).first()
    if user is None:
        # Не раскрываем существование email
        return {"message": "Если аккаунт существует, ссылка отправлена на email"}

    token = secrets.token_urlsafe(32)
    expires = datetime.now(timezone.utc) + timedelta(minutes=15)

    user.password_reset_token = token
    user.password_reset_expires = expires
    db.commit()

    base = PUBLIC_BASE_URL.rstrip("/")
    reset_link = f"{base}/static/index.html#reset?token={token}"
    subject = "Сброс пароля — Market"
    body = (
        f"Здравствуйте, {user.username}!\n\n"
        f"Для сброса пароля перейдите по ссылке:\n{reset_link}\n\n"
        f"Ссылка действует 15 минут.\n"
        f"Если вы не запрашивали сброс — просто проигнорируйте это письмо."
    )
    send_email(to=user.email, subject=subject, body=body)
    return {"message": "Если аккаунт существует, ссылка отправлена на email"}


@router.post("/reset-password")
def reset_password(payload: PasswordReset, db: Session = Depends(get_db)):
    """Сохранить новый пароль по токену из письма."""
    if payload.new_password != payload.password_confirm:
        raise HTTPException(status_code=400, detail="Пароли не совпадают")

    user = db.query(User).filter(User.password_reset_token == payload.token).first()
    if user is None:
        raise HTTPException(status_code=400, detail="Недействительный или истёкший токен")

    if user.password_reset_expires and user.password_reset_expires < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Токен истёк")

    user.hashed_password = hash_password(payload.new_password)
    user.password_reset_token = None
    user.password_reset_expires = None
    db.commit()
    return {"message": "Пароль успешно изменён"}
