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
- CI/CD: GitHub Actions (lint, tests, docker build/publish)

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

Тесты:

```bash
pytest -q
```

---

## CI/CD (GitHub Actions)

На каждый **push/PR в `main`**:

1. **Lint** — `ruff check` + `ruff format --check`
2. **Test** — `alembic upgrade head` + `pytest`
3. **Docker build** — проверка сборки образа

На **push в `main` / тег `v*`**:

- Сборка и публикация образа в **GHCR**
  - `ghcr.io/<owner>/fastapi_market:latest`
  - `ghcr.io/<owner>/fastapi_market:sha-<short>`
  - `ghcr.io/<owner>/fastapi_market:vX.Y.Z` (для тегов)

Workflows:

- `.github/workflows/ci.yml`
- `.github/workflows/docker-publish.yml`

Пакет на GitHub: **Packages** у репозитория (нужен `packages: write`, уже в workflow).

Запуск образа из GHCR:

```bash
docker pull ghcr.io/goltsofficial/fastapi_market:latest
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
tests/               # pytest
scripts/
  entrypoint.sh      # alembic → admin → uvicorn
  create_admin.py
.github/workflows/   # CI/CD
Dockerfile
docker-compose.yml
```
