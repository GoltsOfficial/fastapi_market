"""Отзывы."""

from tests.mixins import ReviewMixin


class TestReviews(ReviewMixin):
    def test_list_empty(self, client, db):
        p = self.make_product(db)
        res = client.get(f"/products/{p.id}/reviews")
        assert res.status_code == 200
        assert res.json() == []

    def test_list_404(self, client):
        assert client.get("/products/99999/reviews").status_code == 404

    def test_rating_endpoint(self, client, db, user):
        p = self.make_product(db)
        self.make_review(db, user, p, rating=5)
        res = client.get(f"/products/{p.id}/rating")
        assert res.status_code == 200
        assert res.json()["avg_rating"] == 5.0
        assert res.json()["reviews_count"] == 1

    def test_create_requires_purchase(self, client, auth_headers, db):
        p = self.make_product(db)
        res = client.post(
            f"/products/{p.id}/reviews",
            headers=auth_headers,
            json={"rating": 5, "text": "топ"},
        )
        assert res.status_code == 403

    def test_create_after_purchase(self, client, auth_headers, db, user):
        p = self.make_product(db)
        self.make_order(db, user, p, status="succeeded")
        res = client.post(
            f"/products/{p.id}/reviews",
            headers=auth_headers,
            json={"rating": 4, "text": "норм"},
        )
        assert res.status_code == 201, res.text
        assert res.json()["rating"] == 4
        assert res.json()["username"] == "user1"

        # повтор
        again = client.post(
            f"/products/{p.id}/reviews",
            headers=auth_headers,
            json={"rating": 3, "text": "ещё"},
        )
        assert again.status_code == 409

    def test_admin_can_review_without_purchase(self, client, admin_headers, db):
        p = self.make_product(db)
        res = client.post(
            f"/products/{p.id}/reviews",
            headers=admin_headers,
            json={"rating": 5, "text": "admin"},
        )
        assert res.status_code == 201

    def test_delete_own(self, client, auth_headers, db, user):
        p = self.make_product(db)
        r = self.make_review(db, user, p)
        res = client.delete(f"/reviews/{r.id}", headers=auth_headers)
        assert res.status_code == 204

    def test_delete_foreign_forbidden(self, client, auth_headers, db, other_user):
        p = self.make_product(db)
        r = self.make_review(db, other_user, p)
        res = client.delete(f"/reviews/{r.id}", headers=auth_headers)
        assert res.status_code == 403

    def test_admin_can_delete_any(self, client, admin_headers, db, user):
        p = self.make_product(db)
        r = self.make_review(db, user, p)
        res = client.delete(f"/reviews/{r.id}", headers=admin_headers)
        assert res.status_code == 204

    def test_admin_patch_review(self, client, admin_headers, db, user):
        p = self.make_product(db)
        r = self.make_review(db, user, p, rating=2, text="плохо")
        res = client.patch(
            f"/admin/reviews/{r.id}",
            headers=admin_headers,
            json={"is_published": False, "text": "модерация", "rating": 1},
        )
        assert res.status_code == 200
        assert res.json()["is_published"] is False
        assert res.json()["rating"] == 1

        # скрытый не в публичном списке
        public = client.get(f"/products/{p.id}/reviews").json()
        assert public == []

    def test_admin_patch_404(self, client, admin_headers):
        res = client.patch(
            "/admin/reviews/99999",
            headers=admin_headers,
            json={"is_published": True},
        )
        assert res.status_code == 404
