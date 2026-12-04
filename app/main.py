# app/main.py
from fastapi import FastAPI
from app.database import engine, Base
# app/main.py  (добавляем роутер)
from app.routers import auth

Base.metadata.create_all(bind=engine)  # на этапе разработки; в проде — Alembic

app = FastAPI()

app.include_router(auth.router)


@app.get("/")
def root():
    return {"message": "base text"}
