# FastAPI Market

Интернет-магазин на FastAPI + SQLAdmin + ЮKassa.

## Возможности

- Каталог категорий и товаров (цена в копейках, остатки)
- **Скидки** на товары (`discount_percent` → `final_price`)
- Корзина и оформление заказа
- Оплата через **ЮKassa** (формат как в `fastapi_with_payment`); без ключа — dev-режим (сразу succeeded)
- Заказы: `Order` + `OrderItem`, история пользователя
- **SQLAdmin** панель `/admin` (пользователи, категории, товары, заказы)
- Регистрация / логин (JWT)
- **Восстановление пароля** по email (или лог в консоль, если SMTP не настроен)
- Frontend в стиле DNS (шапка, поиск, карточки со скидками)

## Быстрый старт

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# опционально скопировать env
cp .env.example .env

uvicorn app.main:app --reload --port 8000
```

Открыть:

- API docs: http://localhost:8000/docs
- Магазин: http://localhost:8000/static/index.html
- Админка SQLAdmin: http://localhost:8000/admin

### Админ

Создать админа (пример):

```bash
python scripts/create_admin.py
```

Или через SQLAdmin / API после регистрации поменять `role` на `admin` в БД.

### ЮKassa

В `.env`:

```
YOOKASSA_SHOP_ID=...
YOOKASSA_SECRET_KEY=...
PUBLIC_BASE_URL=http://localhost:8000
```

Webhook: `POST /payments/webhook`

### SMTP (сброс пароля)

```
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USER=...
SMTP_PASSWORD=...
SMTP_FROM=noreply@example.com
```

Без SMTP ссылка печатается в консоль сервера.

## Структура

```
app/
  main.py          # FastAPI + middleware + routers + SQLAdmin
  models.py        # User, Category, Product, Order, OrderItem
  admin.py         # SQLAdmin views
  routers/         # auth, catalog, cart, admin API, payments
  yookassa_client.py
  email_utils.py
static/            # frontend (DNS-style)
```

## Коммиты (этапы)

1. SQLAdmin
2. Восстановление пароля + скидки в модели
3. Скидки в API/админке
4. Order / OrderItem + ЮKassa
5. Webhook + страница возврата
6. Frontend в стиле DNS
