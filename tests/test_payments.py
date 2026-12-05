"""Webhook ЮKassa."""

from tests.mixins import OrderMixin


class TestPaymentsWebhook(OrderMixin):
    def test_webhook_empty(self, client):
        res = client.post("/payments/webhook", json={})
        assert res.status_code == 200
        assert res.json()["ok"] is True

    def test_webhook_unknown_payment(self, client):
        res = client.post(
            "/payments/webhook",
            json={"object": {"id": "pay_unknown", "status": "succeeded"}},
        )
        assert res.status_code == 200

    def test_webhook_succeeded(self, client, db, user):
        p = self.make_product(db, quantity=5)
        order = self.make_order(
            db,
            user,
            p,
            status="pending",
            delivery_status="awaiting",
            yookassa_payment_id="pay_ok_1",
        )
        before_qty = p.quantity

        res = client.post(
            "/payments/webhook",
            json={"object": {"id": "pay_ok_1", "status": "succeeded"}},
        )
        assert res.status_code == 200
        assert res.json()["status"] == "succeeded"

        db.refresh(order)
        db.refresh(p)
        assert order.status == "succeeded"
        assert p.quantity == before_qty - 1

    def test_webhook_canceled(self, client, db, user):
        order = self.make_order(
            db,
            user,
            status="pending",
            yookassa_payment_id="pay_cancel",
        )
        res = client.post(
            "/payments/webhook",
            json={"object": {"id": "pay_cancel", "status": "canceled"}},
        )
        assert res.status_code == 200
        db.refresh(order)
        assert order.status == "canceled"

    def test_webhook_idempotent(self, client, db, user):
        order = self.make_order(
            db,
            user,
            status="succeeded",
            yookassa_payment_id="pay_done",
        )
        res = client.post(
            "/payments/webhook",
            json={"object": {"id": "pay_done", "status": "succeeded"}},
        )
        assert res.status_code == 200
        db.refresh(order)
        assert order.status == "succeeded"
