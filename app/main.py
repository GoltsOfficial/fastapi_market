# app/main.py
from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from app.database import engine, Base
# app/main.py  (добавляем роутер)
from app.routers import auth, catalog #cart, admin

Base.metadata.create_all(bind=engine)  # на этапе разработки; в проде — Alembic

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500", "http://127.0.0.1:5500"],  # адрес фронта
    allow_credentials=True,
    allow_methods=["*"],  # ← ключевое: разрешает OPTIONS
    allow_headers=["*"],
)

app.include_router(auth.router)
# app.include_router(catalog.router)
# app.include_router(cart.router)
# app.include_router(admin.router)


@app.get("/")
def root():
    return {"message": "base text"}
