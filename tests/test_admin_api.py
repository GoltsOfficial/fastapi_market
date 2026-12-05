"""REST /admin/* (не SQLAdmin)."""

from tests.mixins import CatalogMixin


class TestAdminAPI(CatalogMixin):
    def test_create_category_requires_admin(self, client, auth_headers):
        res = client.post(
            "/admin/categories",
            headers=auth_headers,
            json={"name": "TV"},
        )
        assert res.status_code == 403

    def test_create_update_delete_category(self, client, admin_headers, db):
        res = client.post(
            "/admin/categories",
            headers=admin_headers,
            json={"name": "Smart TV"},
        )
        assert res.status_code == 201
        cat_id = res.json()["id"]
        assert res.json()["slug"] == "smart-tv"

        # duplicate
        dup = client.post(
            "/admin/categories",
            headers=admin_headers,
            json={"name": "Smart TV"},
        )
        assert dup.status_code == 409

        res = client.put(
            f"/admin/categories/{cat_id}",
            headers=admin_headers,
            json={"name": "TV Sets"},
        )
        assert res.status_code == 200
        assert res.json()["slug"] == "tv-sets"

        res = client.delete(f"/admin/categories/{cat_id}", headers=admin_headers)
        assert res.status_code == 204

    def test_products_crud(self, client, admin_headers, db):
        cat = self.make_category(db)
        res = client.post(
            f"/admin/products?category_id={cat.id}",
            headers=admin_headers,
            json={
                "name": "Monitor",
                "description": "4K",
                "price": 30000_00,
                "quantity": 7,
                "discount_percent": 15,
            },
        )
        assert res.status_code == 201, res.text
        pid = res.json()["id"]
        assert res.json()["final_price"] == 25500_00

        res = client.put(
            f"/admin/products/{pid}",
            headers=admin_headers,
            json={
                "name": "Monitor Pro",
                "description": "",
                "price": 40000_00,
                "quantity": 3,
                "discount_percent": 0,
            },
        )
        assert res.status_code == 200
        assert res.json()["name"] == "Monitor Pro"

        res = client.get("/admin/products", headers=admin_headers)
        assert res.status_code == 200
        assert any(p["id"] == pid for p in res.json())

        res = client.delete(f"/admin/products/{pid}", headers=admin_headers)
        assert res.status_code == 204

    def test_create_product_bad_category(self, client, admin_headers):
        res = client.post(
            "/admin/products?category_id=99999",
            headers=admin_headers,
            json={"name": "X", "price": 100, "quantity": 1},
        )
        assert res.status_code == 404

    def test_update_missing(self, client, admin_headers):
        assert (
            client.put(
                "/admin/products/99999",
                headers=admin_headers,
                json={"name": "X", "price": 1, "quantity": 0},
            ).status_code
            == 404
        )
        assert client.delete("/admin/categories/99999", headers=admin_headers).status_code == 404
