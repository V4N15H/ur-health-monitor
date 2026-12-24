"""Пометки о качестве данных в БД."""
import sqlite3
from pathlib import Path

db = Path(__file__).resolve().parents[1] / "data" / "db" / "health.sqlite"

NOTES = [
    (2018, "partial_year", "Частичная загрузка из текстового слоя PDF: население, демография, смертность по причинам, общая и первичная заболеваемость по территориям, общая заболеваемость по классам (республика). Нет: первичной заболеваемости по классам (формат «Зарегистрировано впервые» неоднозначен), агрегатов «Всего по городам/районам», строки г. Можги в заболеваемости (отсутствует в текстовом слое)"),
    (2024, "preliminary", "Выпуск 2024 г. содержит пометку «по предварительным данным»"),
]


def main(conn: sqlite3.Connection | None = None) -> None:
    own = conn is None
    if own:
        conn = sqlite3.connect(db)
    for year, code, message in NOTES:
        sid = conn.execute("SELECT id FROM source_document WHERE year=? AND form='2-C'", (year,)).fetchone()[0]
        exists = conn.execute(
            "SELECT 1 FROM validation_issue WHERE source_id=? AND code=?", (sid, code)
        ).fetchone()
        if not exists:
            conn.execute(
                "INSERT INTO validation_issue (source_id, table_index, severity, code, message) VALUES (?,?,?,?,?)",
                (sid, None, "warning", code, message),
            )
    conn.commit()
    if own:
        conn.close()


if __name__ == "__main__":
    main()
    print("ok")
