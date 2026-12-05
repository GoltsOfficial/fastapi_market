"""Auth API."""

from datetime import datetime, timedelta, timezone

from app.models import User
from app.security import hash_password
from tests.mixins import AuthMixin


class TestAuth(AuthMixin):
    def test_register_ok(self, client):
        data = self.register(client)
        assert data["username"] == "freshuser"
        assert "hashed_password" not in data

    def test_register_duplicate_email(self, client, user):
        res = client.post(
            "/auth/register",
            json={
                "email": user.email,
                "username": "unique_name",
                "password": "secret12",
            },
        )
        assert res.status_code == 409

    def test_register_duplicate_username(self, client, user):
        res = client.post(
            "/auth/register",
            json={
                "email": "uniq@example.com",
                "username": user.username,
                "password": "secret12",
            },
        )
        assert res.status_code == 409

    def test_login_ok(self, client, user):
        headers = self.login(client, "user1", "userpass1")
        assert "Authorization" in headers

    def test_login_bad_password(self, client, user):
        res = client.post(
            "/auth/login",
            json={"username": "user1", "password": "nope"},
        )
        assert res.status_code == 401

    def test_me_unauthorized(self, client):
        res = client.get("/auth/me")
        assert res.status_code in (401, 403)

    def test_me(self, client, auth_headers):
        res = client.get("/auth/me", headers=auth_headers)
        assert res.status_code == 200
        assert res.json()["username"] == "user1"

    def test_update_me_username(self, client, auth_headers):
        res = client.put(
            "/auth/me",
            headers=auth_headers,
            json={"username": "renamed"},
        )
        assert res.status_code == 200
        assert res.json()["username"] == "renamed"

    def test_update_me_email_conflict(self, client, auth_headers, other_user):
        res = client.put(
            "/auth/me",
            headers=auth_headers,
            json={"email": other_user.email},
        )
        assert res.status_code == 400

    def test_update_me_password(self, client, auth_headers):
        res = client.put(
            "/auth/me",
            headers=auth_headers,
            json={"new_password": "newpass99"},
        )
        assert res.status_code == 200
        # старый пароль больше не работает
        bad = client.post(
            "/auth/login",
            json={"username": "user1", "password": "userpass1"},
        )
        assert bad.status_code == 401
        ok = client.post(
            "/auth/login",
            json={"username": "user1", "password": "newpass99"},
        )
        assert ok.status_code == 200

    def test_forgot_and_reset(self, client, db, user):
        res = client.post("/auth/forgot-password", json={"email": user.email})
        assert res.status_code == 200
        db.refresh(user)
        assert user.password_reset_token

        res = client.post(
            "/auth/reset-password",
            json={
                "token": user.password_reset_token,
                "new_password": "reseted1",
                "password_confirm": "reseted1",
            },
        )
        assert res.status_code == 200
        login = client.post(
            "/auth/login",
            json={"username": user.username, "password": "reseted1"},
        )
        assert login.status_code == 200

    def test_reset_password_mismatch(self, client, db, user):
        user.password_reset_token = "tok123"
        user.password_reset_expires = datetime.now(timezone.utc) + timedelta(minutes=10)
        db.commit()
        res = client.post(
            "/auth/reset-password",
            json={
                "token": "tok123",
                "new_password": "aaaaaa",
                "password_confirm": "bbbbbb",
            },
        )
        assert res.status_code == 400

    def test_reset_expired(self, client, db, user):
        user.password_reset_token = "expired"
        user.password_reset_expires = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.commit()
        res = client.post(
            "/auth/reset-password",
            json={
                "token": "expired",
                "new_password": "aaaaaa",
                "password_confirm": "aaaaaa",
            },
        )
        assert res.status_code == 400

    def test_forgot_unknown_email(self, client):
        res = client.post(
            "/auth/forgot-password",
            json={"email": "ghost@example.com"},
        )
        assert res.status_code == 200
