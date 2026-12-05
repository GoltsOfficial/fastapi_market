# app/main.py
from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from starlette.staticfiles import StaticFiles

from app.config import settings
from app.database import engine, Base
from app import models  # noqa: F401
from app.routers import auth, catalog, cart, admin as admin_router, payments, reviews
from app.admin import setup_admin

Base.metadata.create_all(bind=engine)

app = FastAPI(title="FastAPI Market")

app.add_middleware(SessionMiddleware, secret_key=settings.secret_key)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(catalog.router)
app.include_router(cart.router)
app.include_router(admin_router.router)
app.include_router(payments.router)
app.include_router(reviews.router)

setup_admin(app)

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
def root():
    return {
        "message": "FastAPI Market API. Admin: /admin, Docs: /docs, Shop: /static/index.html"
    }
