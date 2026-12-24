"""Создание и наполнение справочников БД."""
from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from .common import AGE_GROUPS, DB_PATH, TERRITORIES, AGGREGATES
from .indicators import INDICATORS

SCHEMA = Path(__file__).with_name("schema.sql")


def connect(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA.read_text(encoding="utf-8"))

    for t in TERRITORIES:
        conn.execute(
            "INSERT INTO territory (code, name, short_name, kind, is_aggregate, sort_order) VALUES (?,?,?,?,?,?)",
            (t["code"], t["name"], t["name"], t["kind"], 0, t["sort"]),
        )
    for t in AGGREGATES:
        conn.execute(
            "INSERT INTO territory (code, name, short_name, kind, is_aggregate, sort_order) VALUES (?,?,?,?,?,?)",
            (t["code"], t["name"], t["name"], t["kind"], 1, t["sort"]),
        )
    for code, name, age_min, age_max in AGE_GROUPS:
        conn.execute(
            "INSERT INTO age_group (code, name, age_min, age_max) VALUES (?,?,?,?)",
            (code, name, age_min, age_max),
        )
    for ind in INDICATORS:
        conn.execute(
            """INSERT INTO indicator
               (code, name, section, icd_class, measure_type, unit, better_direction, methodology)
               VALUES (?,?,?,?,?,?,?,?)""",
            (
                ind["code"], ind["name"], ind["section"], ind["icd_class"],
                ind["measure_type"], ind["unit"], ind["better_direction"],
                "Рассчитано по данным годового статистического сборника 2-С",
            ),
        )
    conn.commit()


def register_source(
    conn: sqlite3.Connection, year: int, file_name: str, file_hash: str = "", edition: str = "final"
) -> int:
    cur = conn.execute(
        """INSERT INTO source_document (year, form, edition, file_name, file_hash, priority, status, imported_at)
           VALUES (?,?,?,?,?,?,?,?)""",
        (year, "2-C", edition, file_name, file_hash, year, "loading", datetime.now().isoformat(timespec="seconds")),
    )
    return int(cur.lastrowid)


if __name__ == "__main__":
    conn = connect()
    init_db(conn)
    print("DB initialized:", DB_PATH)
    for table in ("territory", "age_group", "indicator"):
        print(table, conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
    conn.close()
