def test_root(client):
    res = client.get("/")
    assert res.status_code == 200
    body = res.json()
    assert "message" in body
    assert "Admin" in body["message"] or "admin" in body["message"].lower()


def test_docs_available(client):
    assert client.get("/docs").status_code == 200
