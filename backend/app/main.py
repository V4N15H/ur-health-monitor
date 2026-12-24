"""Точка входа API мониторинга медицинских показателей Удмуртии.

Запуск из корня репозитория:
    uvicorn backend.app.main:app --reload
Документация: http://127.0.0.1:8000/docs
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import admin, analytics, data, meta

app = FastAPI(
    title="Мониторинг медицинских показателей Удмуртской Республики",
    description="REST API над БД сборников 2-С (2015–2024): дашборд, рейтинги, "
                "профили территорий, динамика, прогноз, экспорт.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
)

app.include_router(meta.router, prefix="/api")
app.include_router(data.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")
app.include_router(admin.router, prefix="/api")


@app.get("/api/health")
def health():
    return {"status": "ok"}
