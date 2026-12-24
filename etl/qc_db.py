"""Контроль качества загруженной БД."""
from __future__ import annotations

import sqlite3

from .common import DB_PATH, REPORTS_DIR

KEY = [
    "POP", "DEM.BIRTH", "DEM.DEATH", "DEM.NATURAL", "DEM.DEATH_WA",
    "DEM.INFANT", "DEM.U5", "DEM.CHILD17", "DEM.MATERNAL",
    "MORT.CVD", "MORT.RESP", "MORT.INJURY", "MORT.SUICIDE",
    "MORB.GEN", "MORB.PRIM",
]


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    lines = ["# Контроль качества БД", "", "## Источники"]
    for r in conn.execute("SELECT year, file_name, status, priority FROM source_document ORDER BY year"):
        lines.append(f"- {r['year']}: {r['file_name']} ({r['status']})")

    lines += ["", "## Объём"]
    for tbl in ("source_document", "raw_table", "fact", "indicator", "territory", "validation_issue"):
        n = conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        lines.append(f"- {tbl}: {n}")

    lines += ["", "## Факты по годам", "| Год | Фактов | Показателей | Территорий |", "|---|---|---|---|"]
    for r in conn.execute(
        """SELECT year, COUNT(*) n, COUNT(DISTINCT indicator_id) ind,
                  COUNT(DISTINCT territory_id) terr
           FROM fact GROUP BY year ORDER BY year"""
    ):
        lines.append(f"| {r['year']} | {r['n']} | {r['ind']} | {r['terr']} |")

    lines += ["", "## Покрытие ключевых показателей (число территорий)",
              "| Год | " + " | ".join(KEY) + " |", "|---" * (len(KEY) + 1) + "|"]
    for year in range(2015, 2025):
        vals = []
        for code in KEY:
            n = conn.execute(
                """SELECT COUNT(DISTINCT f.territory_id) n
                   FROM v_current_fact f JOIN indicator i ON i.id=f.indicator_id
                   WHERE i.code=? AND f.year=?""",
                (code, year),
            ).fetchone()["n"]
            vals.append(str(n))
        lines.append(f"| {year} | " + " | ".join(vals) + " |")

    lines += ["", "## Классы болезней: число классов по годам"]
    for year in range(2015, 2025):
        gen = conn.execute(
            """SELECT COUNT(DISTINCT i.code) n FROM v_current_fact f JOIN indicator i ON i.id=f.indicator_id
               WHERE f.year=? AND i.code LIKE 'MORB.GEN.CLASS.%'""", (year,)
        ).fetchone()["n"]
        prim = conn.execute(
            """SELECT COUNT(DISTINCT i.code) n FROM v_current_fact f JOIN indicator i ON i.id=f.indicator_id
               WHERE f.year=? AND i.code LIKE 'MORB.PRIM.CLASS.%'""", (year,)
        ).fetchone()["n"]
        lines.append(f"- {year}: общая {gen}, первичная {prim}")

    lines += ["", "## Численность: сумма 30 территорий против Удмуртии",
              "| Год | Сумма территорий | Удмуртия | Расхождение, % |", "|---|---|---|---|"]
    for year in range(2015, 2025):
        s = conn.execute(
            """SELECT SUM(f.value) v FROM v_current_fact f
               JOIN indicator i ON i.id=f.indicator_id
               JOIN territory t ON t.id=f.territory_id
               JOIN age_group a ON a.id=f.age_group_id
               WHERE i.code='POP' AND f.year=? AND f.sex='all' AND a.code='all'
                 AND t.kind IN ('city','district')""", (year,)
        ).fetchone()["v"]
        u = conn.execute(
            """SELECT f.value v FROM v_current_fact f
               JOIN indicator i ON i.id=f.indicator_id
               JOIN territory t ON t.id=f.territory_id
               JOIN age_group a ON a.id=f.age_group_id
               WHERE i.code='POP' AND f.year=? AND f.sex='all' AND a.code='all'
                 AND t.code='UDM'""", (year,)
        ).fetchone()
        if s and u and u["v"]:
            diff = (s - u["v"]) / u["v"] * 100
            lines.append(f"| {year} | {s:,.0f} | {u['v']:,.0f} | {diff:+.2f} |")
        else:
            lines.append(f"| {year} | — | — | — |")

    lines += ["", "## Дубликаты"]
    dup = conn.execute(
        """SELECT COUNT(*) n FROM (
             SELECT indicator_id, territory_id, year, age_group_id, sex, source_id, COUNT(*) c
             FROM fact GROUP BY 1,2,3,4,5,6 HAVING c > 1)"""
    ).fetchone()["n"]
    lines.append(f"- групп дублей: {dup}")

    REPORTS_DIR.mkdir(exist_ok=True)
    out = REPORTS_DIR / "db_qc.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print("written", out)


if __name__ == "__main__":
    main()
