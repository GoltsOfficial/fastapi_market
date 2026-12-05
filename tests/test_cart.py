from app.models import Category, Product


def _seed_product(db_session, qty=10, price=1000_00, discount=0):
    cat = Category(name="Тест", slug="test-cat")
    db_session.add(cat)
    db_session.commit()
    db_session.refresh(cat)
    p = Product(
        category_id=cat.id,
        name="Гаджет",
        price=price,
        quantity=qty,
        discount_percent=discount,
    )
    db_session.add(p)
    db_session.commit()
    db_session.refresh(p)
    return p


def test_pay_requires_auth(client, db_session):
    p = _seed_product(db_session)
    res = client.post(
        "/cart/pay",
        json={"items": [{"product_id": p.id, "qty": 1}]},
    )
    assert res.status_code in (401, 403)


def test_pay_dev_mode(client, auth_headers, db_session):
    p = _seed_product(db_session, qty=5, price=2000_00, discount=50)
    res = client.post(
        "/cart/pay",
        headers=auth_headers,
        json={
            "items": [{"product_id": p.id, "qty": 2}],
            "shipping_address": "Москва, Тверская 1",
        },
    )
    assert res.status_code == 200, res.text
    data = res.json()
    # final_price = 1000_00 * 2
    assert data["total"] == 2000_00
    assert data["order_id"] is not None

    orders = client.get("/cart/orders", headers=auth_headers)
    assert orders.status_code == 200
    assert len(orders.json()) >= 1
    order = orders.json()[0]
    assert order["status"] == "succeeded"
    assert order["delivery_status"] == "packing"
    assert order["shipping_address"] == "Москва, Тверская 1"


def test_pay_insufficient_stock(client, auth_headers, db_session):
    p = _seed_product(db_session, qty=1)
    res = client.post(
        "/cart/pay",
        headers=auth_headers,
        json={"items": [{"product_id": p.id, "qty": 5}]},
    )
    assert res.status_code == 409
