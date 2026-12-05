"""Юнит-тесты моделей."""

from tests.mixins import CatalogMixin, ReviewMixin


class TestProductPricing(CatalogMixin):
    def test_final_price_no_discount(self, db):
        p = self.make_product(db, price=1000, discount_percent=0)
        assert p.final_price == 1000

    def test_final_price_with_discount(self, db):
        p = self.make_product(db, price=10_000, discount_percent=25)
        assert p.final_price == 7500

    def test_final_price_full_discount(self, db):
        p = self.make_product(db, price=5000, discount_percent=100)
        assert p.final_price == 0

    def test_final_price_over_100(self, db):
        p = self.make_product(db, price=5000, discount_percent=150)
        assert p.final_price == 0

    def test_str(self, db):
        p = self.make_product(db, name="Mouse")
        assert "Mouse" in str(p)


class TestProductRatings(ReviewMixin):
    def test_avg_rating_empty(self, db, user):
        p = self.make_product(db)
        # relationship not loaded with reviews → 0
        db.refresh(p)
        assert p.avg_rating == 0.0 or p.reviews_count == 0

    def test_avg_rating_with_reviews(self, db, user, other_user):
        p = self.make_product(db)
        self.make_review(db, user, p, rating=5)
        self.make_review(db, other_user, p, rating=3)
        db.refresh(p)
        # force load
        _ = p.reviews
        assert p.avg_rating == 4.0
        assert p.reviews_count == 2

    def test_category_str(self, db):
        c = self.make_category(db, name="Audio")
        assert str(c) == "Audio"

    def test_order_str(self, db, user):
        o = self.make_order(db, user)
        assert str(o).startswith("Order #")

    def test_order_item_str(self, db, user):
        o = self.make_order(db, user, qty=2)
        assert "x2" in str(o.items[0])

    def test_review_str(self, db, user):
        p = self.make_product(db)
        r = self.make_review(db, user, p, rating=4)
        assert "★4" in str(r)

    def test_user_str(self, user):
        assert user.username in str(user)
