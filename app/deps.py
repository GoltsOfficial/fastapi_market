# app/deps.py  (общие зависимости — выносим из security.py для чистоты)
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from app.database import SessionLocal, get_db
from app.security import verify_token  # функция из security.py (см. ниже)
from app.models import User


bearer = HTTPBearer(auto_error=False)


def get_optional_user(
        creds: HTTPAuthorizationCredentials | None = Depends(bearer),
        db: Session = Depends(get_db),
) -> User | None:
    """Вернёт User если токен валиден, иначе None. Не бросает 401."""
    if creds is None:
        return None
    try:
        username = verify_token(creds.credentials)
    except Exception:
        return None
    return db.query(User).filter(User.username == username).first()


def get_current_user(
        creds: HTTPAuthorizationCredentials | None = Depends(bearer),
        db: Session = Depends(get_db),
) -> User:
    """Обязательный логин — иначе 401."""
    user = get_optional_user(creds, db)
    if user is None:
        from fastapi import HTTPException
        raise HTTPException(401, "Требуется авторизация")
    return user


def get_admin(
        user: User = Depends(get_current_user),
) -> User:
    if user.role != "admin":
        from fastapi import HTTPException
        raise HTTPException(403, "Недостаточно прав")
    return user
