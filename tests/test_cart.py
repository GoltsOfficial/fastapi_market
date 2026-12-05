"""Корзина и заказы."""

from tests.mixins import OrderMixin


class TestCart(OrderMixin):
    def test_pay_requires_auth(self, client, db):
        p = self.make_product(db)
        res = client.post("/cart/pay", json={"items": [{"product_id": p.id, "qty": 1}]})
        assert res.status_code in (401, 403)

    def test_pay_empty(self, client, auth_headers):
        res = client.post("/cart/pay", headers=auth_headers, json={"items": []})
        assert res.status_code == 400

    def test_pay_dev_mode_success(self, client, auth_headers, db):
        p = self.make_product(db, price=2000_00, discount_percent=50, quantity=5)
        res = client.post(
            "/cart/pay",
            headers=auth_headers,
            json={
                "items": [{"product_id": p.id, "qty": 2}],
                "shipping_address": "СПб, Невский 1",
            },
        )
        assert res.status_code == 200, res.text
        data = res.json()
        assert data["total"] == 2000_00  # 1000 * 2
        assert data["order_id"]

        orders = client.get("/cart/orders", headers=auth_headers).json()
        assert orders[0]["status"] == "succeeded"
        assert orders[0]["delivery_status"] == "packing"
        assert orders[0]["shipping_address"] == "СПб, Невский 1"
        assert len(orders[0]["items"]) == 1

        db.refresh(p)
        assert p.quantity == 3

    def test_pay_insufficient_stock(self, client, auth_headers, db):
        p = self.make_product(db, quantity=1)
        res = client.post(
            "/cart/pay",
            headers=auth_headers,
            json={"items": [{"product_id": p.id, "qty": 5}]},
        )
        assert res.status_code == 409

    def test_pay_bad_qty(self, client, auth_headers, db):
        p = self.make_product(db)
        res = client.post(
            "/cart/pay",
            headers=auth_headers,
            json={"items": [{"product_id": p.id, "qty": 0}]},
        )
        assert res.status_code == 400

    def test_pay_missing_product(self, client, auth_headers):
        res = client.post(
            "/cart/pay",
            headers=auth_headers,
            json={"items": [{"product_id": 99999, "qty": 1}]},
        )
        assert res.status_code == 404

    def test_get_order(self, client, auth_headers, db, user):
        order = self.make_order(db, user)
        res = client.get(f"/cart/orders/{order.id}", headers=auth_headers)
        assert res.status_code == 200
        assert res.json()["id"] == order.id

    def test_get_foreign_order_hidden(self, client, auth_headers, db, other_user):
        order = self.make_order(db, other_user)
        res = client.get(f"/cart/orders/{order.id}", headers=auth_headers)
        assert res.status_code == 404

    def test_admin_sees_any_order(self, client, admin_headers, db, user):
        order = self.make_order(db, user)
        res = client.get(f"/cart/orders/{order.id}", headers=admin_headers)
        assert res.status_code == 200

    def test_update_delivery_admin(self, client, admin_headers, db, user):
        order = self.make_order(db, user, delivery_status="packing")
        res = client.patch(
            f"/cart/orders/{order.id}/delivery",
            headers=admin_headers,
            json={
                "delivery_status": "shipped",
                "tracking_number": "RU123",
                "delivery_comment": "в пути",
            },
        )
        assert res.status_code == 200, res.text
        assert res.json()["delivery_status"] == "shipped"
        assert res.json()["tracking_number"] == "RU123"

    def test_update_delivery_forbidden_for_user(self, client, auth_headers, db, user):
        order = self.make_order(db, user)
        res = client.patch(
            f"/cart/orders/{order.id}/delivery",
            headers=auth_headers,
            json={"delivery_status": "delivered"},
        )
        assert res.status_code == 403

    def test_update_delivery_bad_status(self, client, admin_headers, db, user):
        order = self.make_order(db, user)
        res = client.patch(
            f"/cart/orders/{order.id}/delivery",
            headers=admin_headers,
            json={"delivery_status": "flying"},
        )
        assert res.status_code == 400
