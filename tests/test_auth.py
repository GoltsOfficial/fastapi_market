def test_register_and_login(client):
    res = client.post(
        "/auth/register",
        json={
            "email": "new@example.com",
            "username": "newbie",
            "password": "secret12",
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["username"] == "newbie"
    assert data["email"] == "new@example.com"
    assert "hashed_password" not in data

    res = client.post(
        "/auth/login",
        json={"username": "newbie", "password": "secret12"},
    )
    assert res.status_code == 200
    assert "access_token" in res.json()


def test_register_duplicate_email(client, regular_user):
    res = client.post(
        "/auth/register",
        json={
            "email": regular_user.email,
            "username": "othername",
            "password": "secret12",
        },
    )
    assert res.status_code == 409


def test_login_invalid(client, regular_user):
    res = client.post(
        "/auth/login",
        json={"username": "user1", "password": "wrong"},
    )
    assert res.status_code == 401


def test_me_requires_auth(client):
    res = client.get("/auth/me")
    assert res.status_code in (401, 403)


def test_me(client, auth_headers):
    res = client.get("/auth/me", headers=auth_headers)
    assert res.status_code == 200
    assert res.json()["username"] == "user1"


def test_forgot_password_unknown_email(client):
    res = client.post(
        "/auth/forgot-password",
        json={"email": "nobody@example.com"},
    )
    # не раскрываем существование email
    assert res.status_code == 200
