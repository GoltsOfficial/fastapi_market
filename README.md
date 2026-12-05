# FastAPI Market

Учебный интернет-магазин на **FastAPI** + **SQLAdmin** + **PostgreSQL** + **ЮKassa**.

## Возможности

- Каталог категорий и товаров (цены в копейках, остатки, скидки)
- Корзина, заказы, оплата через ЮKassa (или dev-режим без ключа)
- Статусы доставки: ожидает → сборка → в пути → доставлен
- Отзывы и рейтинг товаров (после покупки)
- SQLAdmin `/admin` — пользователи, товары, заказы, доставка, отзывы
- JWT-авторизация, восстановление пароля по email
- Frontend в стиле DNS
- Alembic-миграции, Docker one-command запуск

---

## Быстрый старт (Docker) — одна команда

```bash
cp .env.example .env && docker compose up --build
```

После старта:

| Что | URL |
|-----|-----|
| Магазин | http://localhost:8000/static/index.html |
| API Docs | http://localhost:8000/docs |
| SQLAdmin | http://localhost:8000/admin |

Логин админа по умолчанию: **admin** / **admin12345** (из `.env`).

Остановка:

```bash
docker compose down
```

Сброс данных БД:

```bash
docker compose down -v
```

---

## Локальный запуск без Docker

```bash
cp .env.example .env
```

В `.env` укажи SQLite или локальный Postgres:

```bash
# пример для SQLite
echo 'DATABASE_URL=sqlite:///./app.db' >> .env
```

```bash
python -m venv .venv
```

```bash
source .venv/bin/activate
```

Windows:

```bash
.venv\Scripts\activate
```

```bash
pip install -r requirements.txt
```

```bash
alembic upgrade head
```

```bash
python scripts/create_admin.py
```

```bash
uvicorn app.main:app --reload --port 8000
```

---

## Переменные окружения

Все настройки — в `.env` (шаблон `.env.example`):

| Переменная | Описание |
|------------|----------|
| `SECRET_KEY` | JWT и сессии админки |
| `PUBLIC_BASE_URL` | Ссылки в письмах и return_url ЮKassa |
| `POSTGRES_*` | Параметры Postgres в compose |
| `BOOTSTRAP_ADMIN_*` | Админ, создаваемый при старте |
| `SMTP_*` | Почта для сброса пароля (опционально) |
| `YOOKASSA_*` | Платёжный шлюз (опционально) |
| `CORS_ORIGINS` | Разрешённые origins через запятую |

---

## Полезные команды

Логи приложения:

```bash
docker compose logs -f app
```

Миграции вручную в контейнере:

```bash
docker compose exec app alembic upgrade head
```

Новая миграция (локально, с активным venv):

```bash
alembic revision --autogenerate -m "описание"
```

```bash
alembic upgrade head
```

---

## Структура

```
app/
  config.py          # настройки из .env
  main.py            # FastAPI + SQLAdmin
  models.py          # User, Category, Product, Order, Review
  admin.py           # SQLAdmin views
  routers/           # auth, catalog, cart, payments, reviews
  yookassa_client.py
static/              # frontend (DNS-style)
alembic/             # миграции
scripts/
  entrypoint.sh      # alembic → admin → uvicorn
  create_admin.py
Dockerfile
docker-compose.yml
```
