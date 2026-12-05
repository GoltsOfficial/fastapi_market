"""Создать/обновить admin из env."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import settings
from app.database import SessionLocal, engine, Base
from app.models import User
from app.security import hash_password

Base.metadata.create_all(bind=engine)

db = SessionLocal()
try:
    username = settings.bootstrap_admin_username
    existing = db.query(User).filter(User.username == username).first()
    if existing:
        existing.role = "admin"
        existing.email = settings.bootstrap_admin_email
        existing.hashed_password = hash_password(settings.bootstrap_admin_password)
        db.commit()
        print(f"Админ обновлён: {username} / {settings.bootstrap_admin_password}")
    else:
        user = User(
            email=settings.bootstrap_admin_email,
            username=username,
            hashed_password=hash_password(settings.bootstrap_admin_password),
            role="admin",
        )
        db.add(user)
        db.commit()
        print(f"Админ создан: {username} / {settings.bootstrap_admin_password}")
finally:
    db.close()
