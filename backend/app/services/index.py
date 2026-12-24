"""Интегральный индекс здоровья территории (план §2.4).

Три субиндекса — демография, смертность, заболеваемость. Каждый — среднее
процентильных рангов территории по входящим показателям с учётом
направления («меньше — лучше» инвертируется): 100 — лучшая территория
по показателю, 0 — худшая. Интегральный индекс — среднее трёх субиндексов.
Процентильная нормировка устойчива к выбросам и не требует внешних норм.
"""
from __future__ import annotations

import sqlite3

SUBINDEXES = {
    "demography": [
        ("DEM.BIRTH", "all", "all"),
        ("DEM.DEATH", "all", "all"),
        ("DEM.NATURAL", "all", "all"),
        ("DEM.DEATH_WA", "wa", "all"),
        ("DEM.INFANT", "infant", "all"),
        ("DEM.CHILD17", "ch17", "all"),
    ],
    "mortality": [
        ("MORT.CVD", "all", "all"),
        ("MORT.RESP", "all", "all"),
        ("MORT.INJURY", "all", "all"),
    ],
    "morbidity": [
        ("MORB.GEN", "all", "all"),
        ("MORB.PRIM", "all", "all"),
    ],
}


def _percentile_ranks(values: dict[str, float], down: bool) -> dict[str, float]:
    """Процентильный ранг 0..100: 100 — лучшая территория."""
    ordered = sorted(values.values(), reverse=not down)
    n = len(ordered)
    if n < 2:
        return {k: 50.0 for k in values}
    ranks = {}
    for code, v in values.items():
        better = sum(1 for o in ordered if (o > v if not down else o < v))
        ranks[code] = round(100 * (n - 1 - better) / (n - 1), 1) if better < n else 0.0
    return ranks


def compute_index(conn: sqlite3.Connection, year: int) -> list[dict]:
    directions = {r[0]: r[1] for r in conn.execute("SELECT code, better_direction FROM indicator")}
    names = {r[0]: r[1] for r in conn.execute("SELECT code, name FROM territory WHERE kind IN ('city','district')")}

    # значения всех KPI по муниципалитетам
    per_indicator: dict[tuple, dict[str, float]] = {}
    for group in SUBINDEXES.values():
        for code, age, sex in group:
            rows = conn.execute(
                """SELECT t.code, f.value FROM v_current_fact f
                   JOIN indicator i ON i.id = f.indicator_id
                   JOIN territory t ON t.id = f.territory_id
                   JOIN age_group a ON a.id = f.age_group_id
                   WHERE i.code = ? AND f.year = ? AND a.code = ? AND f.sex = ?
                     AND t.kind IN ('city','district') AND f.value IS NOT NULL""",
                (code, year, age, sex),
            ).fetchall()
            per_indicator[(code, age, sex)] = {t: v for t, v in rows}

    ranks = {
        key: _percentile_ranks(vals, directions.get(key[0]) == "down")
        for key, vals in per_indicator.items()
    }

    result = []
    for terr, name in names.items():
        subs = {}
        for section, indicators in SUBINDEXES.items():
            vals = [ranks[(code, age, sex)][terr]
                    for code, age, sex in indicators
                    if terr in ranks[(code, age, sex)]]
            subs[section] = round(sum(vals) / len(vals), 1) if vals else None
        present = [v for v in subs.values() if v is not None]
        result.append({
            "code": terr,
            "name": name,
            "subindexes": subs,
            "index": round(sum(present) / len(present), 1) if present else None,
        })
    result.sort(key=lambda r: (r["index"] is None, -(r["index"] or 0)))
    for n, r in enumerate(result, start=1):
        r["rank"] = n
    return result


def threshold_status(conn: sqlite3.Connection, indicator_code: str, year: int,
                     value: float | None) -> str | None:
    """Светофор по экспертным порогам: green | yellow | red | None."""
    if value is None:
        return None
    rows = conn.execute(
        """SELECT t.comparator, t.value, t.color FROM threshold t
           JOIN indicator i ON i.id = t.indicator_id
           WHERE i.code = ? AND t.year_from <= ? AND t.year_to >= ?
             AND t.color IN ('green','yellow','red')
           ORDER BY CASE t.color WHEN 'green' THEN 0 WHEN 'yellow' THEN 1 ELSE 2 END""",
        (indicator_code, year, year),
    ).fetchall()
    for comp, border, color in rows:
        if comp == "<=" and value <= border:
            return color
        if comp == "<" and value < border:
            return color
        if comp == ">=" and value >= border:
            return color
        if comp == ">" and value > border:
            return color
    return None
