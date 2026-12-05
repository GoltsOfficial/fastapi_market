"""
Админка SQLAdmin — управление пользователями, категориями, товарами и заказами.
"""

from markupsafe import Markup
from sqladmin import Admin, ModelView
from sqladmin.authentication import AuthenticationBackend
from starlette.requests import Request

from app.database import SessionLocal, engine
from app.models import Category, Product, User, Order, OrderItem
from app.security import verify_password


class AdminAuth(AuthenticationBackend):
    """Логин в /admin только для role=admin."""

    async def login(self, request: Request) -> bool:
        form = await request.form()
        username = form.get("username")
        password = form.get("password")
        if not username or not password:
            return False

        db = SessionLocal()
        try:
            user = db.query(User).filter(User.username == str(username)).first()
            if user is None:
                return False
            if user.role != "admin":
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


def _role_badge(user: User, _attr) -> Markup:
    if user.role == "admin":
        return Markup('<span style="background:#fee2e2;color:#b91c1c;padding:2px 8px;border-radius:999px;font-size:12px;">admin</span>')
    return Markup('<span style="background:#f3f4f6;color:#374151;padding:2px 8px;border-radius:999px;font-size:12px;">user</span>')


def _price_cell(product: Product, _attr) -> Markup:
    rub = product.price / 100
    if product.discount_percent and product.discount_percent > 0:
        final = product.final_price / 100
        return Markup(
            f'<span style="text-decoration:line-through;color:#9ca3af;">{rub:,.0f}</span> '
            f'<strong style="color:#dc2626;">{final:,.0f} ₽</strong> '
            f'<span style="background:#fef2f2;color:#dc2626;padding:1px 6px;border-radius:4px;font-size:11px;">-{product.discount_percent}%</span>'
            .replace(",", " ")
        )
    return Markup(f"{rub:,.0f} ₽".replace(",", " "))


def _status_cell(order: Order, _attr) -> Markup:
    kinds = {
        "succeeded": ("#dcfce7", "#166534", "оплачен"),
        "pending": ("#fef9c3", "#854d0e", "ожидание"),
        "canceled": ("#fee2e2", "#991b1b", "отменён"),
    }
    bg, color, label = kinds.get(order.status, ("#f3f4f6", "#374151", order.status))
    return Markup(
        f'<span style="background:{bg};color:{color};padding:2px 8px;border-radius:999px;font-size:12px;">{label}</span>'
    )


def _amount_cell(order: Order, _attr) -> Markup:
    rub = order.total_amount / 100
    return Markup(f"{rub:,.2f} ₽".replace(",", " "))


class UserAdmin(ModelView, model=User):
    column_list = [User.id, User.username, User.email, User.role, User.created_at]
    column_labels = {
        User.id: "ID",
        User.username: "Логин",
        User.email: "Email",
        User.role: "Роль",
        User.created_at: "Создан",
    }
    column_searchable_list = [User.username, User.email]
    column_sortable_list = [User.id, User.username, User.role, User.created_at]
    column_formatters = {User.role: _role_badge}
    form_columns = [User.username, User.email, User.hashed_password, User.role]
    name = "Пользователь"
    name_plural = "Пользователи"
    icon = "fa-solid fa-users"
    page_size = 25


class CategoryAdmin(ModelView, model=Category):
    column_list = [Category.id, Category.name, Category.slug, Category.created_at]
    column_labels = {
        Category.id: "ID",
        Category.name: "Название",
        Category.slug: "Slug",
        Category.created_at: "Создана",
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
        Product.id,
        Product.name,
        Product.category_id,
        Product.price,
        Product.discount_percent,
        Product.quantity,
        Product.image_url,
        Product.created_at,
    ]
    column_labels = {
        Product.id: "ID",
        Product.name: "Название",
        Product.category_id: "Категория",
        Product.price: "Цена",
        Product.discount_percent: "Скидка %",
        Product.quantity: "Остаток",
        Product.image_url: "Картинка",
        Product.created_at: "Создан",
    }
    column_searchable_list = [Product.name, Product.description]
    column_sortable_list = [Product.id, Product.name, Product.price, Product.quantity, Product.discount_percent]
    column_formatters = {Product.price: _price_cell}
    form_columns = [
        Product.category_id,
        Product.name,
        Product.description,
        Product.price,
        Product.discount_percent,
        Product.quantity,
        Product.image_url,
    ]
    name = "Товар"
    name_plural = "Товары"
    icon = "fa-solid fa-box"
    page_size = 25


class OrderAdmin(ModelView, model=Order):
    column_list = [
        Order.id,
        Order.user_id,
        Order.total_amount,
        Order.status,
        Order.yookassa_payment_id,
        Order.created_at,
    ]
    column_labels = {
        Order.id: "ID",
        Order.user_id: "User ID",
        Order.total_amount: "Сумма",
        Order.status: "Статус",
        Order.yookassa_payment_id: "YooKassa ID",
        Order.created_at: "Дата",
    }
    column_searchable_list = [Order.yookassa_payment_id, Order.status]
    column_sortable_list = [Order.id, Order.status, Order.created_at, Order.total_amount]
    column_formatters = {
        Order.status: _status_cell,
        Order.total_amount: _amount_cell,
    }
    form_columns = [Order.user_id, Order.total_amount, Order.status, Order.yookassa_payment_id]
    column_filters = [Order.status, Order.user_id]
    name = "Заказ"
    name_plural = "Заказы"
    icon = "fa-solid fa-receipt"
    page_size = 25


class OrderItemAdmin(ModelView, model=OrderItem):
    column_list = [
        OrderItem.id,
        OrderItem.order_id,
        OrderItem.product_name,
        OrderItem.unit_price,
        OrderItem.quantity,
        OrderItem.discount_percent,
    ]
    column_labels = {
        OrderItem.id: "ID",
        OrderItem.order_id: "Заказ",
        OrderItem.product_name: "Товар",
        OrderItem.unit_price: "Цена",
        OrderItem.quantity: "Кол-во",
        OrderItem.discount_percent: "Скидка %",
    }
    name = "Позиция заказа"
    name_plural = "Позиции заказов"
    icon = "fa-solid fa-list"
    page_size = 50


def setup_admin(app) -> Admin:
    authentication_backend = AdminAuth(secret_key="change-me-in-prod-42chars!")
    admin = Admin(
        app,
        engine,
        authentication_backend=authentication_backend,
        title="Market Admin",
    )
    admin.add_view(UserAdmin)
    admin.add_view(CategoryAdmin)
    admin.add_view(ProductAdmin)
    admin.add_view(OrderAdmin)
    admin.add_view(OrderItemAdmin)
    return admin
