"""Точечные проверки данных."""
from __future__ import annotations

import sqlite3
from pathlib import Path

from .common import DB_PATH, REPORTS_DIR

TASK_CLASSES = [
    "A00_B99", "C00_D48", "E00_E90", "G00_G99", "H00_H59", "H60_H95",
    "I00_I99", "J00_J99", "K00_K93", "L00_L99", "M00_M99", "N00_N99", "S00_T98",
]


def rows(conn, sql, args=()):
    return conn.execute(sql, args).fetchall()


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    out = []
    out.append("КЛАССЫ: наличие 13 классов задания по годам (общая/первичная)")
    for year in range(2015, 2025):
        missing_gen, missing_prim = [], []
        for code in TASK_CLASSES:
            g = conn.execute(
                "SELECT COUNT(*) FROM v_current_fact f JOIN indicator i ON i.id=f.indicator_id WHERE i.code=? AND f.year=?",
                (f"MORB.GEN.CLASS.{code}", year),
            ).fetchone()[0]
            p = conn.execute(
                "SELECT COUNT(*) FROM v_current_fact f JOIN indicator i ON i.id=f.indicator_id WHERE i.code=? AND f.year=?",
                (f"MORB.PRIM.CLASS.{code}", year),
            ).fetchone()[0]
            if not g:
                missing_gen.append(code)
            if not p:
                missing_prim.append(code)
        out.append(f"{year}: общая отсутствуют {missing_gen or '—'}; первичная отсутствуют {missing_prim or '—'}")

    out.append("")
    out.append("УДМУРТИЯ: ключевые показатели по годам")
    keys = ["DEM.BIRTH", "DEM.DEATH", "DEM.NATURAL", "DEM.DEATH_WA", "DEM.INFANT",
            "DEM.U5", "DEM.CHILD17", "MORT.CVD", "MORT.RESP", "MORT.INJURY",
            "MORB.GEN", "MORB.PRIM"]
    out.append("год " + " ".join(k.split(".")[-1] for k in keys))
    age_map = {
        "DEM.DEATH_WA": ("wa", "all"),
        "DEM.INFANT": ("infant", "all"),
        "DEM.U5": ("ch4", "all"),
        "DEM.CHILD17": ("ch17", "all"),
        "DEM.MATERNAL": ("all", "f"),
    }
    for year in range(2015, 2025):
        vals = []
        for key in keys:
            age, sex = age_map.get(key, ("all", "all"))
            r = conn.execute(
                """SELECT f.value FROM v_current_fact f
                   JOIN indicator i ON i.id=f.indicator_id
                   JOIN territory t ON t.id=f.territory_id
                   JOIN age_group a ON a.id=f.age_group_id
                   WHERE i.code=? AND t.code='UDM' AND f.year=? AND a.code=? AND f.sex=?
                   LIMIT 1""",
                (key, year, age, sex),
            ).fetchone()
            vals.append(f"{r[0]:.1f}" if r and r[0] is not None else "—")
        out.append(f"{year} " + " ".join(vals))

    out.append("")
    out.append("НАСЕЛЕНИЕ УДМУРТИИ (на начало года)")
    for year in range(2015, 2025):
        r = conn.execute(
            """SELECT f.value, s.year FROM v_current_fact f
               JOIN indicator i ON i.id=f.indicator_id
               JOIN territory t ON t.id=f.territory_id
               JOIN age_group a ON a.id=f.age_group_id
               JOIN source_document s ON s.id=f.source_id
               WHERE i.code='POP' AND t.code='UDM' AND f.year=? AND a.code='all' AND f.sex='all'
               ORDER BY s.year DESC LIMIT 1""",
            (year,),
        ).fetchone()
        out.append(f"{year}: {r[0]:,.0f} (источник {r[1]})" if r else f"{year}: —")

    out.append("")
    out.append("ЧИСЛО ФАКТОВ ПО ИСТОЧНИКАМ")
    for r in rows(conn, """SELECT s.year, s.file_name, COUNT(f.id), SUM(CASE WHEN f.value IS NULL THEN 1 ELSE 0 END)
                           FROM source_document s LEFT JOIN fact f ON f.source_id=s.id
                           GROUP BY s.id ORDER BY s.year"""):
        out.append(f"{r[0]}: {r[1]} фактов={r[2]} пустых={r[3]}")

    REPORTS_DIR.mkdir(exist_ok=True)
    path = REPORTS_DIR / "checks.txt"
    path.write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out[:20]))
    print("written", path)
    conn.close()


if __name__ == "__main__":
    main()
