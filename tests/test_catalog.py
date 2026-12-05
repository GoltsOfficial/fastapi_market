"""Каталог."""

from tests.mixins import CatalogMixin, ReviewMixin


class TestCatalog(ReviewMixin):
    def test_categories_empty(self, client):
        assert client.get("/categories").json() == []

    def test_categories_and_products(self, client, db):
        cat = self.make_category(db, name="Phones", slug="phones")
        self.make_product(db, cat, name="Pixel", price=50_000_00, quantity=3, discount_percent=10)
        self.make_product(db, cat, name="Hidden", quantity=0)  # не в выдаче

        res = client.get("/categories")
        assert res.status_code == 200
        assert res.json()[0]["slug"] == "phones"

        res = client.get("/categories/phones/products")
        assert res.status_code == 200
        items = res.json()
        assert len(items) == 1
        assert items[0]["name"] == "Pixel"
        assert items[0]["final_price"] == 45_000_00

    def test_category_not_found(self, client):
        assert client.get("/categories/nope/products").status_code == 404

    def test_get_product(self, client, db):
        p = self.make_product(db, name="Keyboard")
        res = client.get(f"/products/{p.id}")
        assert res.status_code == 200
        assert res.json()["name"] == "Keyboard"

    def test_get_product_404(self, client):
        assert client.get("/products/99999").status_code == 404

    def test_search(self, client, db):
        cat = self.make_category(db)
        self.make_product(db, cat, name="iPhone 15 Pro")
        self.make_product(db, cat, name="Galaxy S24")
        res = client.get("/products", params={"q": "iphone"})
        assert res.status_code == 200
        names = [p["name"] for p in res.json()]
        assert any("iPhone" in n for n in names)
        assert all("Galaxy" not in n for n in names)

    def test_filter_by_category_id(self, client, db):
        a = self.make_category(db, name="A", slug="a")
        b = self.make_category(db, name="B", slug="b")
        self.make_product(db, a, name="InA")
        self.make_product(db, b, name="InB")
        res = client.get("/products", params={"category_id": a.id})
        names = [p["name"] for p in res.json()]
        assert names == ["InA"]

    def test_ratings_on_product(self, client, db, user):
        p = self.make_product(db)
        self.make_review(db, user, p, rating=4)
        res = client.get(f"/products/{p.id}")
        assert res.json()["avg_rating"] == 4.0
        assert res.json()["reviews_count"] == 1
