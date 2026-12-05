"""
Админка SQLAdmin — удобное управление данными магазина.
"""

from markupsafe import Markup
from sqladmin import Admin, ModelView
from sqladmin.authentication import AuthenticationBackend
from starlette.requests import Request
from wtforms import SelectField, TextAreaField

from app.database import SessionLocal, engine
from app.models import Category, Product, User, Order, OrderItem, Review
from app.security import verify_password


class AdminAuth(AuthenticationBackend):
    async def login(self, request: Request) -> bool:
        form = await request.form()
        username = form.get("username")
        password = form.get("password")
        if not username or not password:
            return False
        db = SessionLocal()
        try:
            user = db.query(User).filter(User.username == str(username)).first()
            if user is None or user.role != "admin":
                return False
            if not verify_password(str(password), user.hashed_password):
                return False
            request.session.update({"admin_user_id": user.id})
            return True
        finally:
            db.close()

    async def logout(self, request: Request) -> bool:
        request.session.clear()
        return True

    async def authenticate(self, request: Request) -> bool:
        return bool(request.session.get("admin_user_id"))


def _badge(text: str, bg: str, color: str) -> Markup:
    return Markup(
        f'<span style="background:{bg};color:{color};padding:2px 8px;'
        f'border-radius:999px;font-size:12px;white-space:nowrap;">{text}</span>'
    )


def _role_badge(user: User, _attr) -> Markup:
    if user.role == "admin":
        return _badge("admin", "#fee2e2", "#b91c1c")
    return _badge("user", "#f3f4f6", "#374151")


def _price_cell(product: Product, _attr) -> Markup:
    rub = product.price / 100
    if product.discount_percent and product.discount_percent > 0:
        final = product.final_price / 100
        return Markup(
            f'<span style="text-decoration:line-through;color:#9ca3af;">{rub:,.0f}</span> '
            f'<strong style="color:#dc2626;">{final:,.0f} ₽</strong> '
            f'<span style="background:#fef2f2;color:#dc2626;padding:1px 6px;border-radius:4px;font-size:11px;">'
            f'-{product.discount_percent}%</span>'.replace(",", " ")
        )
    return Markup(f"{rub:,.0f} ₽".replace(",", " "))


def _pay_status(order: Order, _attr) -> Markup:
    kinds = {
        "succeeded": ("#dcfce7", "#166534", "оплачен"),
        "pending": ("#fef9c3", "#854d0e", "ожидание"),
        "canceled": ("#fee2e2", "#991b1b", "отменён"),
    }
    bg, color, label = kinds.get(order.status, ("#f3f4f6", "#374151", order.status))
    return _badge(label, bg, color)


def _delivery_status(order: Order, _attr) -> Markup:
    kinds = {
        "awaiting": ("#f3f4f6", "#374151", "ожидает"),
        "packing": ("#dbeafe", "#1e40af", "сборка"),
        "shipped": ("#e0e7ff", "#3730a3", "в пути"),
        "delivered": ("#dcfce7", "#166534", "доставлен"),
        "returned": ("#ffedd5", "#9a3412", "возврат"),
        "canceled": ("#fee2e2", "#991b1b", "отменён"),
    }
    bg, color, label = kinds.get(
        order.delivery_status, ("#f3f4f6", "#374151", order.delivery_status or "—")
    )
    return _badge(label, bg, color)


def _amount_cell(order: Order, _attr) -> Markup:
    rub = order.total_amount / 100
    return Markup(f"<strong>{rub:,.2f} ₽</strong>".replace(",", " "))


def _stars(review: Review, _attr) -> Markup:
    n = max(0, min(5, review.rating or 0))
    return Markup(f'<span style="color:#f59e0b;letter-spacing:1px;">{"★" * n}{"☆" * (5 - n)}</span>')


def _published(review: Review, _attr) -> Markup:
    if review.is_published:
        return _badge("опубликован", "#dcfce7", "#166534")
    return _badge("скрыт", "#f3f4f6", "#6b7280")


class UserAdmin(ModelView, model=User):
    column_list = [User.id, User.username, User.email, User.role, User.created_at]
    column_labels = {
        User.id: "ID", User.username: "Логин", User.email: "Email",
        User.role: "Роль", User.created_at: "Создан",
    }
    column_searchable_list = [User.username, User.email]
    column_sortable_list = [User.id, User.username, User.role, User.created_at]
    column_formatters = {User.role: _role_badge}
    form_columns = [User.username, User.email, User.hashed_password, User.role]
    form_overrides = {"role": SelectField}
    form_args = {"role": {"choices": [("user", "user"), ("admin", "admin")]}}
    name = "Пользователь"
    name_plural = "Пользователи"
    icon = "fa-solid fa-users"
    page_size = 25


class CategoryAdmin(ModelView, model=Category):
    column_list = [Category.id, Category.name, Category.slug, Category.created_at]
    column_labels = {
        Category.id: "ID", Category.name: "Название",
        Category.slug: "Slug", Category.created_at: "Создана",
    }
    column_searchable_list = [Category.name, Category.slug]
    column_sortable_list = [Category.id, Category.name]
    form_columns = [Category.name, Category.slug]
    name = "Категория"
    name_plural = "Категории"
    icon = "fa-solid fa-folder"
    page_size = 25


class ProductAdmin(ModelView, model=Product):
    column_list = [
        Product.id, Product.name, Product.category_id, Product.price,
        Product.discount_percent, Product.quantity, Product.image_url, Product.created_at,
    ]
    column_labels = {
        Product.id: "ID", Product.name: "Название", Product.category_id: "Категория",
        Product.price: "Цена", Product.discount_percent: "Скидка %",
        Product.quantity: "Остаток", Product.image_url: "Картинка",
        Product.created_at: "Создан", Product.description: "Описание",
    }
    column_searchable_list = [Product.name, Product.description]
    column_sortable_list = [
        Product.id, Product.name, Product.price, Product.quantity, Product.discount_percent,
    ]
    column_formatters = {Product.price: _price_cell}
    form_columns = [
        Product.category_id, Product.name, Product.description,
        Product.price, Product.discount_percent, Product.quantity, Product.image_url,
    ]
    form_overrides = {"description": TextAreaField}
    name = "Товар"
    name_plural = "Товары"
    icon = "fa-solid fa-box"
    page_size = 25


class OrderAdmin(ModelView, model=Order):
    column_list = [
        Order.id, Order.user_id, Order.total_amount, Order.status,
        Order.delivery_status, Order.tracking_number, Order.shipping_address, Order.created_at,
    ]
    column_labels = {
        Order.id: "ID", Order.user_id: "User",
        Order.total_amount: "Сумма", Order.status: "Оплата",
        Order.delivery_status: "Доставка", Order.tracking_number: "Трек",
        Order.shipping_address: "Адрес", Order.delivery_comment: "Комментарий",
        Order.yookassa_payment_id: "YooKassa", Order.created_at: "Создан",
        Order.updated_at: "Обновлён",
    }
    column_searchable_list = [
        Order.yookassa_payment_id, Order.tracking_number, Order.shipping_address,
    ]
    column_sortable_list = [
        Order.id, Order.status, Order.delivery_status, Order.created_at, Order.total_amount,
    ]
    column_formatters = {
        Order.status: _pay_status,
        Order.delivery_status: _delivery_status,
        Order.total_amount: _amount_cell,
    }
    form_columns = [
        Order.user_id, Order.total_amount, Order.status, Order.delivery_status,
        Order.shipping_address, Order.tracking_number, Order.delivery_comment,
        Order.yookassa_payment_id,
    ]
    form_overrides = {
        "status": SelectField,
        "delivery_status": SelectField,
        "shipping_address": TextAreaField,
        "delivery_comment": TextAreaField,
    }
    form_args = {
        "status": {
            "choices": [
                ("pending", "pending — ожидание"),
                ("succeeded", "succeeded — оплачен"),
                ("canceled", "canceled — отменён"),
            ]
        },
        "delivery_status": {
            "choices": [
                ("awaiting", "awaiting — ожидает"),
                ("packing", "packing — сборка"),
                ("shipped", "shipped — в пути"),
                ("delivered", "delivered — доставлен"),
                ("returned", "returned — возврат"),
                ("canceled", "canceled — отменён"),
            ]
        },
    }
    column_filters = [Order.status, Order.delivery_status, Order.user_id]
    name = "Заказ"
    name_plural = "Заказы"
    icon = "fa-solid fa-truck"
    page_size = 25


class OrderItemAdmin(ModelView, model=OrderItem):
    column_list = [
        OrderItem.id, OrderItem.order_id, OrderItem.product_name,
        OrderItem.unit_price, OrderItem.quantity, OrderItem.discount_percent,
    ]
    column_labels = {
        OrderItem.id: "ID", OrderItem.order_id: "Заказ",
        OrderItem.product_name: "Товар", OrderItem.unit_price: "Цена",
        OrderItem.quantity: "Кол-во", OrderItem.discount_percent: "Скидка %",
    }
    column_searchable_list = [OrderItem.product_name]
    column_filters = [OrderItem.order_id]
    name = "Позиция заказа"
    name_plural = "Позиции заказов"
    icon = "fa-solid fa-list"
    page_size = 50


class ReviewAdmin(ModelView, model=Review):
    column_list = [
        Review.id, Review.product_id, Review.user_id, Review.rating,
        Review.text, Review.is_published, Review.created_at,
    ]
    column_labels = {
        Review.id: "ID", Review.product_id: "Товар", Review.user_id: "User",
        Review.rating: "Оценка", Review.text: "Текст",
        Review.is_published: "Статус", Review.created_at: "Дата",
    }
    column_searchable_list = [Review.text]
    column_sortable_list = [Review.id, Review.rating, Review.created_at, Review.is_published]
    column_formatters = {
        Review.rating: _stars,
        Review.is_published: _published,
    }
    form_columns = [
        Review.product_id, Review.user_id, Review.rating, Review.text, Review.is_published,
    ]
    form_overrides = {"text": TextAreaField, "is_published": SelectField, "rating": SelectField}
    form_args = {
        "is_published": {"choices": [(1, "опубликован"), (0, "скрыт")]},
        "rating": {"choices": [(i, f"{i} ★") for i in range(1, 6)]},
    }
    column_filters = [Review.product_id, Review.user_id, Review.is_published, Review.rating]
    name = "Отзыв"
    name_plural = "Отзывы"
    icon = "fa-solid fa-star"
    page_size = 25


def setup_admin(app) -> Admin:
    authentication_backend = AdminAuth(secret_key="change-me-in-prod-42chars!")
    admin = Admin(
        app, engine,
        authentication_backend=authentication_backend,
        title="Market Admin",
    )
    admin.add_view(UserAdmin)
    admin.add_view(CategoryAdmin)
    admin.add_view(ProductAdmin)
    admin.add_view(OrderAdmin)
    admin.add_view(OrderItemAdmin)
    admin.add_view(ReviewAdmin)
    return admin
