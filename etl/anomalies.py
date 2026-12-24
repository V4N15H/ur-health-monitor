"""Поиск аномалий и расхождений между источниками."""
from __future__ import annotations

import sqlite3
from pathlib import Path

from .common import DB_PATH, REPORTS_DIR

KEY = [
    "DEM.BIRTH", "DEM.DEATH", "DEM.DEATH_WA", "DEM.INFANT", "DEM.U5",
    "DEM.CHILD17", "MORT.CVD", "MORT.RESP", "MORT.INJURY", "MORB.GEN", "MORB.PRIM",
]


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA temp_store = MEMORY")
    lines = ["# Аномалии и расхождения", ""]

    lines.append("## Скачки год к году более 40% (Удмуртия)")
    for code in KEY:
        prev = None
        for r in conn.execute(
            """SELECT f.year, f.value FROM v_current_fact f
               JOIN indicator i ON i.id=f.indicator_id
               JOIN territory t ON t.id=f.territory_id
               JOIN age_group a ON a.id=f.age_group_id
               WHERE i.code=? AND t.code='UDM' AND a.code='all' AND f.sex='all'
               ORDER BY f.year""",
            (code,),
        ):
            if prev and prev[1] and r["value"]:
                change = (r["value"] - prev[1]) / abs(prev[1]) * 100
                if abs(change) > 40:
                    lines.append(f"- {code}: {prev[0]}={prev[1]:.1f} → {r['year']}={r['value']:.1f} ({change:+.1f}%)")
            prev = (r["year"], r["value"])

    lines.append("")
    lines.append("## Расхождения между источниками (один год, разные выпуски)")
    rows = conn.execute(
        """SELECT i.code, t.code terr, f.year, f.age_group_id, f.sex,
                  COUNT(DISTINCT ROUND(f.value, 4)) nv,
                  MIN(f.value) mn, MAX(f.value) mx
           FROM fact f JOIN indicator i ON i.id=f.indicator_id
           JOIN territory t ON t.id=f.territory_id
           GROUP BY i.code, t.code, f.year, f.age_group_id, f.sex
           HAVING nv > 1"""
    ).fetchall()
    lines.append(f"- ключей с разными значениями: {len(rows)}")
    for r in rows[:40]:
        lines.append(
            f"  - {r['code']} / {r['terr']} / {r['year']}: {r['mn']:.2f} … {r['mx']:.2f}"
        )

    lines.append("")
    lines.append("## Предварительные данные 2024")
    lines.append("- выпуск 2024 г. содержит пометку «*по предварительным данным»; значения 2024 г. могут быть уточнены.")

    REPORTS_DIR.mkdir(exist_ok=True)
    out = REPORTS_DIR / "anomalies.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print("written", out)


if __name__ == "__main__":
    main()
