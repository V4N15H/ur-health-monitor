"""Ключевые показатели и расчёты дашборда/профиля."""
from __future__ import annotations

import sqlite3

from .index import threshold_status

# (код показателя, возрастная группа, пол) — блоки «Демография», «Смертность», «Заболеваемость»
KPI = [
    ("DEM.BIRTH", "all", "all"),
    ("DEM.DEATH", "all", "all"),
    ("DEM.NATURAL", "all", "all"),
    ("DEM.DEATH_WA", "wa", "all"),
    ("DEM.INFANT", "infant", "all"),
    ("DEM.CHILD17", "ch17", "all"),
    ("MORT.CVD", "all", "all"),
    ("MORT.RESP", "all", "all"),
    ("MORT.INJURY", "all", "all"),
    ("MORB.GEN", "all", "all"),
    ("MORB.PRIM", "all", "all"),
]


def indicator_meta(conn: sqlite3.Connection, code: str) -> dict | None:
    r = conn.execute(
        "SELECT code, name, section, unit, better_direction FROM indicator WHERE code = ?",
        (code,),
    ).fetchone()
    return dict(r) if r else None


def fact_value(conn: sqlite3.Connection, code: str, territory: str, year: int,
               age: str, sex: str) -> float | None:
    r = conn.execute(
        """SELECT f.value FROM v_current_fact f
           JOIN indicator i ON i.id = f.indicator_id
           JOIN territory t ON t.id = f.territory_id
           JOIN age_group a ON a.id = f.age_group_id
           WHERE i.code = ? AND t.code = ? AND f.year = ? AND a.code = ? AND f.sex = ?""",
        (code, territory, year, age, sex),
    ).fetchone()
    return r["value"] if r else None


def kpi_item(conn: sqlite3.Connection, code: str, age: str, sex: str,
             territory: str, year: int) -> dict:
    meta = indicator_meta(conn, code) or {}
    cur = fact_value(conn, code, territory, year, age, sex)
    prev = fact_value(conn, code, territory, year - 1, age, sex)
    item = {
        "code": code,
        "name": meta.get("name"),
        "section": meta.get("section"),
        "unit": meta.get("unit"),
        "age": age,
        "sex": sex,
        "year": year,
        "value": cur,
        "prev_value": prev,
        "rf_value": fact_value(conn, code, "RF", year, age, sex),
        "pfo_value": fact_value(conn, code, "PFO", year, age, sex),
        "better_direction": meta.get("better_direction", "neutral"),
        "status": "no_data",
    }
    if cur is not None and prev is not None:
        item["delta"] = round(cur - prev, 2)
        item["delta_pct"] = round((cur - prev) / abs(prev) * 100, 1) if prev else None
        direction = meta.get("better_direction", "neutral")
        if direction == "up":
            item["status"] = "better" if cur > prev else "worse" if cur < prev else "same"
        elif direction == "down":
            item["status"] = "better" if cur < prev else "worse" if cur > prev else "same"
        else:
            item["status"] = "same"
    elif cur is not None:
        item["status"] = "ok"
    item["threshold_status"] = threshold_status(conn, code, year, cur)
    return item


def municipality_ranks(conn: sqlite3.Connection, code: str, year: int,
                       age: str, sex: str) -> list[dict]:
    """Рейтинг муниципалитетов по показателю (агрегаты исключены)."""
    rows = conn.execute(
        """SELECT t.code, t.name, t.kind, f.value FROM v_current_fact f
           JOIN indicator i ON i.id = f.indicator_id
           JOIN territory t ON t.id = f.territory_id
           JOIN age_group a ON a.id = f.age_group_id
           WHERE i.code = ? AND f.year = ? AND a.code = ? AND f.sex = ?
             AND t.kind IN ('city', 'district') AND f.value IS NOT NULL
           ORDER BY f.value DESC""",
        (code, year, age, sex),
    ).fetchall()
    return [
        {"rank": n, "code": r["code"], "name": r["name"], "kind": r["kind"], "value": r["value"]}
        for n, r in enumerate(rows, start=1)
    ]
