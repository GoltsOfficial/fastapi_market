"""Переиспользуемые mixin-классы для API-тестов."""

from __future__ import annotations

from app.models import Category, Order, OrderItem, Product, Review, User
from app.security import hash_password


class AuthMixin:
    """Хелперы авторизации поверх client-фикстуры."""

    def login(self, client, username: str, password: str) -> dict:
        res = client.post("/auth/login", json={"username": username, "password": password})
        assert res.status_code == 200, res.text
        token = res.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    def register(
        self,
        client,
        *,
        email: str = "fresh@example.com",
        username: str = "freshuser",
        password: str = "secret12",
    ) -> dict:
        res = client.post(
            "/auth/register",
            json={"email": email, "username": username, "password": password},
        )
        assert res.status_code == 201, res.text
        return res.json()


class CatalogMixin:
    """Создание категорий и товаров в БД."""

    def make_category(self, db, name: str = "Ноутбуки", slug: str | None = None) -> Category:
        cat = Category(name=name, slug=slug or name.lower().replace(" ", "-"))
        db.add(cat)
        db.commit()
        db.refresh(cat)
        return cat

    def make_product(
        self,
        db,
        category: Category | None = None,
        *,
        name: str = "Товар",
        price: int = 10_000_00,
        quantity: int = 10,
        discount_percent: int = 0,
        description: str = "",
        image_url: str = "",
    ) -> Product:
        if category is None:
            category = self.make_category(db)
        product = Product(
            category_id=category.id,
            name=name,
            description=description,
            price=price,
            quantity=quantity,
            discount_percent=discount_percent,
            image_url=image_url,
        )
        db.add(product)
        db.commit()
        db.refresh(product)
        return product


class OrderMixin(CatalogMixin):
    """Заказы и позиции."""

    def make_order(
        self,
        db,
        user: User,
        product: Product | None = None,
        *,
        qty: int = 1,
        status: str = "succeeded",
        delivery_status: str = "packing",
        shipping_address: str = "Москва",
        yookassa_payment_id: str | None = None,
    ) -> Order:
        if product is None:
            product = self.make_product(db)
        unit = product.final_price
        order = Order(
            user_id=user.id,
            total_amount=unit * qty,
            status=status,
            delivery_status=delivery_status,
            shipping_address=shipping_address,
            yookassa_payment_id=yookassa_payment_id,
        )
        db.add(order)
        db.flush()
        db.add(
            OrderItem(
                order_id=order.id,
                product_id=product.id,
                product_name=product.name,
                unit_price=unit,
                quantity=qty,
                discount_percent=product.discount_percent or 0,
            )
        )
        db.commit()
        db.refresh(order)
        return order


class ReviewMixin(OrderMixin):
    """Отзывы."""

    def make_review(
        self,
        db,
        user: User,
        product: Product,
        *,
        rating: int = 5,
        text: str = "Отлично",
        is_published: int = 1,
    ) -> Review:
        review = Review(
            product_id=product.id,
            user_id=user.id,
            rating=rating,
            text=text,
            is_published=is_published,
        )
        db.add(review)
        db.commit()
        db.refresh(review)
        return review


class UserFactoryMixin:
    def make_user(
        self,
        db,
        *,
        username: str = "factory_user",
        email: str = "factory@test.local",
        password: str = "pass1234",
        role: str = "user",
    ) -> User:
        u = User(
            username=username,
            email=email,
            hashed_password=hash_password(password),
            role=role,
        )
        db.add(u)
        db.commit()
        db.refresh(u)
        return u
