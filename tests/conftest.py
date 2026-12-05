"""Глобальные фикстуры pytest."""

from __future__ import annotations

import os

# env до импорта app
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SECRET_KEY"] = "ci-secret-key-for-tests-only-32b"
os.environ["PUBLIC_BASE_URL"] = "http://testserver"
os.environ["YOOKASSA_SECRET_KEY"] = ""
os.environ["YOOKASSA_SHOP_ID"] = "test-shop"
os.environ["SMTP_HOST"] = ""
os.environ["BOOTSTRAP_ADMIN_USERNAME"] = "admin"
os.environ["BOOTSTRAP_ADMIN_EMAIL"] = "admin@example.com"
os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = "admin12345"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import User
from app.security import hash_password


@pytest.fixture()
def engine():
    eng = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(eng, "connect")
    def _fk(dbapi_conn, _):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(bind=eng)
    yield eng
    Base.metadata.drop_all(bind=eng)
    eng.dispose()


@pytest.fixture()
def db(engine):
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = Session()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db):
    def _override():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = _override
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def admin_user(db) -> User:
    user = User(
        email="admin@test.local",
        username="admin",
        hashed_password=hash_password("admin12345"),
        role="admin",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture()
def user(db) -> User:
    u = User(
        email="user@test.local",
        username="user1",
        hashed_password=hash_password("userpass1"),
        role="user",
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


@pytest.fixture()
def other_user(db) -> User:
    u = User(
        email="other@test.local",
        username="other",
        hashed_password=hash_password("otherpass"),
        role="user",
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


@pytest.fixture()
def auth_headers(client, user):
    res = client.post("/auth/login", json={"username": "user1", "password": "userpass1"})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


@pytest.fixture()
def admin_headers(client, admin_user):
    res = client.post("/auth/login", json={"username": "admin", "password": "admin12345"})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


@pytest.fixture()
def other_headers(client, other_user):
    res = client.post("/auth/login", json={"username": "other", "password": "otherpass"})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}
