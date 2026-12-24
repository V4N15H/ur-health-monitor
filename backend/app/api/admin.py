"""Админка: импорт новых выпусков сборника (план §6, этап 6).

POST /api/import принимает DOCX выпуска (конвертация DOC → DOCX выполняется
офлайн через LibreOffice, см. README), разбирает его ETL-парсером и
загружает в БД новой редакцией с наивысшим приоритетом версионности.
Доступ — по заголовку X-Admin-Token (по умолчанию 'admin-demo', переопределяется
переменной окружения URHM_ADMIN_TOKEN).
"""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, Header, HTTPException, UploadFile

from ..core.config import ADMIN_TOKEN, ROOT
from ..core.db import get_conn

router = APIRouter(tags=["admin"])

UPLOAD_DIR = ROOT / "data" / "interim" / "uploads"


def _check_token(x_admin_token: str | None) -> None:
    if x_admin_token != ADMIN_TOKEN:
        raise HTTPException(403, "неверный X-Admin-Token")


@router.post("/import")
def import_edition(year: int, file: UploadFile, form: str = "2-C",
                   x_admin_token: str | None = Header(default=None),
                   conn=Depends(get_conn)):
    _check_token(x_admin_token)
    if form != "2-C":
        raise HTTPException(400, "поддерживается только форма 2-С")
    if not 2015 <= year <= 2100:
        raise HTTPException(400, "некорректный год")
    if not (file.filename or "").lower().endswith(".docx"):
        raise HTTPException(400, "ожидается файл .docx")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    dest = UPLOAD_DIR / f"{year}_{Path(file.filename).name}"
    dest.write_bytes(file.file.read())

    from etl.load import load_document
    from etl.validate import main as validate

    try:
        tables, facts = load_document(conn, dest, year)
    except Exception as exc:  # парсер не должен ронять API
        raise HTTPException(422, f"ошибка разбора выпуска: {exc}") from exc

    # новая редакция — наивысший приоритет версионности
    source_id = conn.execute(
        "SELECT id FROM source_document WHERE year = ? ORDER BY id DESC LIMIT 1", (year,)
    ).fetchone()[0]
    conn.execute(
        "UPDATE source_document SET priority = (SELECT MAX(priority) + 1 FROM source_document) WHERE id = ?",
        (source_id,),
    )
    conn.commit()
    stats = validate(conn)
    return {
        "source_id": source_id,
        "year": year,
        "file": dest.name,
        "tables_parsed": tables,
        "facts_loaded": facts,
        "validation": stats,
    }


@router.get("/import")
def import_batches(conn=Depends(get_conn)):
    rows = conn.execute(
        """SELECT b.id, s.year, s.file_name, b.status, b.tables_parsed,
                  b.facts_loaded, b.finished_at, b.log
           FROM import_batch b JOIN source_document s ON s.id = b.source_id
           ORDER BY b.id DESC"""
    ).fetchall()
    return {"items": [dict(r) for r in rows]}


@router.get("/import/{batch_id}")
def import_batch(batch_id: int, conn=Depends(get_conn)):
    row = conn.execute(
        """SELECT b.id, b.source_id, s.year, s.file_name, b.status,
                  b.tables_parsed, b.facts_loaded, b.log
           FROM import_batch b JOIN source_document s ON s.id = b.source_id
           WHERE b.id = ?""",
        (batch_id,),
    ).fetchone()
    if not row:
        raise HTTPException(404, "партия импорта не найдена")
    issues = conn.execute(
        "SELECT severity, code, message FROM validation_issue WHERE source_id = ?",
        (row["source_id"],),
    ).fetchall()
    return {"batch": dict(row), "issues": [dict(i) for i in issues]}
