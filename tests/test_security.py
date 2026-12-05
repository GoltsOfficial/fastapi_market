"""Юнит-тесты security."""

from datetime import timedelta

import pytest
from jose import JWTError

from app.security import (
    create_access_token,
    hash_password,
    verify_password,
    verify_token,
)


class TestPassword:
    def test_hash_and_verify(self):
        h = hash_password("my-secret")
        assert h != "my-secret"
        assert verify_password("my-secret", h)
        assert not verify_password("wrong", h)


class TestJWT:
    def test_create_and_verify(self):
        token = create_access_token({"sub": "alice"})
        assert verify_token(token) == "alice"

    def test_custom_expiry(self):
        token = create_access_token({"sub": "bob"}, expires_delta=timedelta(minutes=5))
        assert verify_token(token) == "bob"

    def test_invalid_token(self):
        with pytest.raises(JWTError):
            verify_token("not.a.token")
