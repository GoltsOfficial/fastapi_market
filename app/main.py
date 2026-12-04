# app/main.py
from fastapi import FastAPI
from app.database import engine, Base

Base.metadata.create_all(bind=engine)  # на этапе разработки; в проде — Alembic

app = FastAPI()


@app.get("/")
def root():
    return {"message": "base text"}
