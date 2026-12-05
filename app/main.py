# app/main.py
from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from starlette.staticfiles import StaticFiles

from app.routers import auth, catalog, cart, admin as admin_router, payments
from app.admin import setup_admin

# В проде схему поднимает Alembic (`alembic upgrade head`).
# create_all оставлен как fallback для чистого старта без миграций.
from app.database import engine, Base  # noqa: E402
from app import models  # noqa: F401,E402

Base.metadata.create_all(bind=engine)

app = FastAPI(title="FastAPI Market")

app.add_middleware(
    SessionMiddleware,
    secret_key="change-me-in-prod-42chars!",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5500",
        "http://127.0.0.1:5500",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(catalog.router)
app.include_router(cart.router)
app.include_router(admin_router.router)
app.include_router(payments.router)

setup_admin(app)

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def root():
    return {
        "message": "FastAPI Market API. Admin: /admin, Docs: /docs, Shop: /static/index.html"
    }
