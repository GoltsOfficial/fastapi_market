# app/database.py
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.orm import sessionmaker, DeclarativeBase

DATABASE_URL = "sqlite:///./app.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _sqlite_add_column(table: str, column: str, coltype: str) -> None:
    """Добавить колонку, если её ещё нет (только SQLite)."""
    if not DATABASE_URL.startswith("sqlite"):
        return
    insp = inspect(engine)
    if table not in insp.get_table_names():
        return
    cols = {c["name"] for c in insp.get_columns(table)}
    if column in cols:
        return
    with engine.begin() as conn:
        conn.execute(text(f'ALTER TABLE {table} ADD COLUMN {column} {coltype}'))


def ensure_schema() -> None:
    """create_all + soft-migrate для dev SQLite."""
    Base.metadata.create_all(bind=engine)
    # users
    _sqlite_add_column("users", "password_reset_token", "VARCHAR(64)")
    _sqlite_add_column("users", "password_reset_expires", "DATETIME")
    # products
    _sqlite_add_column("products", "discount_percent", "INTEGER DEFAULT 0")
