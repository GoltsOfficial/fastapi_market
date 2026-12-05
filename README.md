# FastAPI Market

Интернет-магазин на FastAPI + SQLAdmin + ЮKassa + Alembic.

## Возможности

- Каталог категорий и товаров (цена в копейках, остатки)
- **Скидки** на товары (`discount_percent` → `final_price`)
- Корзина и оформление заказа
- Оплата через **ЮKassa** (без ключа — dev-режим)
- Заказы: `Order` + `OrderItem`
- **SQLAdmin** `/admin`
- JWT auth + **восстановление пароля**
- Frontend в стиле DNS
- **Alembic** миграции

## Быстрый старт

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

# миграции
alembic upgrade head

python scripts/create_admin.py
uvicorn app.main:app --reload --port 8000
```

- Магазин: http://localhost:8000/static/index.html
- SQLAdmin: http://localhost:8000/admin  (admin / admin12345)
- Docs: http://localhost:8000/docs

### Новая миграция

```bash
alembic revision --autogenerate -m "описание"
alembic upgrade head
```

### ЮKassa / SMTP

См. `.env.example`.
