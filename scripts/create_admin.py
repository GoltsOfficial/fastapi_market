"""Создать пользователя-админа. Запуск: python scripts/create_admin.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import SessionLocal, engine, Base
from app.models import User
from app.security import hash_password

Base.metadata.create_all(bind=engine)

db = SessionLocal()
try:
    existing = db.query(User).filter(User.username == "admin").first()
    if existing:
        existing.role = "admin"
        existing.hashed_password = hash_password("admin12345")
        db.commit()
        print("Админ обновлён: admin / admin12345")
    else:
        user = User(
            email="admin@example.com",
            username="admin",
            hashed_password=hash_password("admin12345"),
            role="admin",
        )
        db.add(user)
        db.commit()
        print("Админ создан: admin / admin12345")
finally:
    db.close()
