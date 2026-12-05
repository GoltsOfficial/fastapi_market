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
- CI/CD: GitHub Actions (lint, tests ≥80% coverage, docker build/publish)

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

```bash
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
pip install -r requirements-dev.txt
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

## Тесты

Структура:

```
tests/
  conftest.py       # фикстуры client / db / users
  mixins.py         # AuthMixin, CatalogMixin, OrderMixin, ReviewMixin
  test_auth.py
  test_catalog.py
  test_cart.py
  test_admin_api.py
  test_reviews.py
  test_payments.py
  test_models.py
  test_security.py
  test_deps.py
  test_config.py
  test_health.py
```

Запуск:

```bash
pytest
```

С покрытием (порог **80%**):

```bash
pytest --cov=app --cov-report=term-missing --cov-fail-under=80
```

Из покрытия исключены только `app/admin.py` (SQLAdmin UI) и `app/yookassa_client.py` (живой SDK).

---

## CI/CD (GitHub Actions)

На каждый **push/PR в `main`**:

1. **Lint** — `ruff check`
2. **Test + coverage** — `pytest --cov-fail-under=80`
3. **Docker build**

На **push в `main` / тег `v*`** — публикация образа в GHCR.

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

```bash
docker compose logs -f app
```

```bash
docker compose exec app alembic upgrade head
```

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
  config.py
  main.py
  models.py
  admin.py
  routers/
static/
alembic/
tests/                 # pytest + mixins
scripts/
.github/workflows/
Dockerfile
docker-compose.yml
```
