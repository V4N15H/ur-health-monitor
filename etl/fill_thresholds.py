"""Наполнение таблицы threshold порогами «светофора» (план §2.5).

Для каждого KPI дашборда и каждого года рассчитываются экспертно-
статистические пороги по 30 муниципалитетам:
- «down» (меньше — лучше): green ≤ среднее; yellow ≤ среднее + 1σ; red > +1σ;
- «up» (больше — лучше):   green ≥ среднее; yellow ≥ среднее − 1σ; red < −1σ.

Эталонные ориентиры — значения РФ и ПФО за тот же год (comparator '=' ,
color 'benchmark'). Официальные целевые значения (Указ № 474 и пр.) при
появлении добавляются с source='Указ 474' — механизм тот же.
"""
from __future__ import annotations

import sqlite3
from statistics import mean, pstdev

from .common import DB_PATH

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

MIN_TERRITORIES = 20


def _values(conn, code, year, age, sex):
    rows = conn.execute(
        """SELECT t.code, f.value FROM v_current_fact f
           JOIN indicator i ON i.id = f.indicator_id
           JOIN territory t ON t.id = f.territory_id
           JOIN age_group a ON a.id = f.age_group_id
           WHERE i.code = ? AND f.year = ? AND a.code = ? AND f.sex = ?
             AND f.value IS NOT NULL""",
        (code, year, age, sex),
    ).fetchall()
    mun = [v for t, v in rows if t not in ("UDM", "CITIES", "DISTRICTS", "PFO", "RF", "REPUBLIC_INST")]
    bench = {t: v for t, v in rows if t in ("RF", "PFO")}
    return mun, bench


def main(conn: sqlite3.Connection | None = None) -> dict:
    own = conn is None
    if own:
        conn = sqlite3.connect(DB_PATH)
    ind_ids = {r[0]: r[1] for r in conn.execute("SELECT code, id FROM indicator")}
    direction = {r[0]: r[1] for r in conn.execute("SELECT code, better_direction FROM indicator")}
    years = [r[0] for r in conn.execute("SELECT DISTINCT year FROM fact ORDER BY year")]

    conn.execute("DELETE FROM threshold WHERE source LIKE 'экспертно%' OR source LIKE 'эталон%'")
    inserted = 0
    for code, age, sex in KPI:
        ind_id = ind_ids.get(code)
        if not ind_id:
            continue
        down = direction.get(code) == "down"
        for year in years:
            mun, bench = _values(conn, code, year, age, sex)
            if len(mun) >= MIN_TERRITORIES:
                m, sd = mean(mun), pstdev(mun)
                if down:
                    bands = [("<=", m, "green", "экспертно: среднее"),
                             ("<=", m + sd, "yellow", "экспертно: +1σ"),
                             (">", m + sd, "red", "экспертно: +1σ")]
                else:
                    bands = [(">=", m, "green", "экспертно: среднее"),
                             (">=", m - sd, "yellow", "экспертно: −1σ"),
                             ("<", m - sd, "red", "экспертно: −1σ")]
                for comp, value, color, source in bands:
                    conn.execute(
                        """INSERT INTO threshold
                           (indicator_id, year_from, year_to, comparator, value, color, source)
                           VALUES (?,?,?,?,?,?,?)""",
                        (ind_id, year, year, comp, round(value, 3), color, source),
                    )
                    inserted += 1
            for terr, value in bench.items():
                conn.execute(
                    """INSERT INTO threshold
                       (indicator_id, year_from, year_to, comparator, value, color, source)
                       VALUES (?,?,?,?,?,?,?)""",
                    (ind_id, year, year, "=", value, "benchmark", f"эталон {terr} {year}"),
                )
                inserted += 1
    conn.commit()
    if own:
        conn.close()
    return {"inserted": inserted}


if __name__ == "__main__":
    print(main())
