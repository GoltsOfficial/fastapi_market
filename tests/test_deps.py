"""deps: optional user / admin."""

from app.deps import get_admin, get_current_user, get_optional_user
from app.models import User
from app.security import create_access_token


class DummyCreds:
    def __init__(self, token: str):
        self.credentials = token


class TestDeps:
    def test_optional_none(self, db):
        assert get_optional_user(None, db) is None

    def test_optional_bad_token(self, db):
        assert get_optional_user(DummyCreds("bad"), db) is None

    def test_optional_ok(self, db, user):
        token = create_access_token({"sub": user.username})
        found = get_optional_user(DummyCreds(token), db)
        assert found is not None
        assert found.id == user.id

    def test_current_user_raises(self, db):
        import pytest
        from fastapi import HTTPException

        with pytest.raises(HTTPException) as ei:
            get_current_user(None, db)
        assert ei.value.status_code == 401

    def test_get_admin_forbidden(self, user):
        import pytest
        from fastapi import HTTPException

        with pytest.raises(HTTPException) as ei:
            get_admin(user)
        assert ei.value.status_code == 403

    def test_get_admin_ok(self, admin_user):
        assert get_admin(admin_user).role == "admin"
