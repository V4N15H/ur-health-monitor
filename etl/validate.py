"""Валидация сумм по территориям (план §5.2, правило 4).

Две проверки по каждой группе «показатель × год × возраст × пол» в
v_current_fact, где есть ≥ 25 муниципалитетов и строка «Удмуртия»:

- абсолютные показатели (unit = «чел.»): Σ(города + районы) ≈ Удмуртия;
- ставки на всё население (age = all, sex = all, unit «на 1000» /
  «на 100 000»): взвешенное по численности населения среднее
  Σ(rate_i × pop_i) / Σ(pop_i) ≈ ставка Удмуртии.

Особенности источника, учтённые в проверке:
- в таблицах заболеваемости г. Можга не выделен (входит в Можгинский
  район) — для morbidity вес Можгинского берётся с населением Можги;
- итоги заболеваемости по Удмуртии в выпусках 2015–2019 и 2022 гг. на
  ~3 % выше суммы территорий (случаи вне муниципальной разбивки) —
  для morbidity допуск 5 %, для остальных разделов 0,5 %.

Расхождения пишутся в validation_issue (code = 'sum_mismatch') и в отчёт
reports/sums.md. severity 'error': отклонение > 3 допусков (для
morbidity — > 12 %).
"""
from __future__ import annotations

import sqlite3
from collections import defaultdict
from pathlib import Path

from .common import DB_PATH, REPORTS_DIR

MUN_KINDS = ("city", "district")
TOL_REL = 0.005
TOL_REL_MORBIDITY = 0.05
FLOORS = {"чел.": 1.0, "на 1000": 0.15, "на 100 000": 1.5}
MIN_MUN = 25
EXCLUDE = {"DEM.PERINATAL", "DEM.STILLBIRTH", "DEM.EARLY_NEONATAL"}
# в таблицах заболеваемости г. Можга входит в Можгинский район
MORBIDITY_MERGE = {"MOZHGINSKY": "MOZHGA"}


def _groups(rows):
    groups = defaultdict(lambda: {"mun": {}, "udm": None})
    for r in rows:
        key = (r["icode"], r["unit"], r["section"], r["year"], r["age"], r["sex"])
        g = groups[key]
        if r["kind"] in MUN_KINDS:
            g["mun"][r["tcode"]] = r["value"]
        elif r["tcode"] == "UDM":
            g["udm"] = r["value"]
    return groups


def run_checks(conn: sqlite3.Connection):
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """SELECT i.code icode, i.unit, i.section, f.year, a.code age, f.sex,
                  t.code tcode, t.kind, f.value
           FROM v_current_fact f
           JOIN indicator i ON i.id = f.indicator_id
           JOIN territory t ON t.id = f.territory_id
           JOIN age_group a ON a.id = f.age_group_id
           WHERE f.value IS NOT NULL AND f.value_status IN ('ok', 'zero')"""
    ).fetchall()
    groups = _groups(rows)

    pop = {}  # (год, территория) -> численность
    for (icode, _unit, _sec, year, age, sex), g in groups.items():
        if icode == "POP" and age == "all" and sex == "all":
            for tcode, v in g["mun"].items():
                pop[(year, tcode)] = v

    issues = []
    checked = 0
    for (icode, unit, section, year, age, sex), g in sorted(groups.items()):
        if icode in EXCLUDE:
            continue
        if g["udm"] is None or len(g["mun"]) < MIN_MUN:
            continue
        if unit == "чел.":
            estimate = sum(g["mun"].values())
            kind = "сумма"
        elif age == "all" and sex == "all" and unit in ("на 1000", "на 100 000"):
            pairs = []
            for t, v in g["mun"].items():
                p = pop.get((year, t))
                if p is None:
                    continue
                if section == "morbidity" and t in MORBIDITY_MERGE:
                    p += pop.get((year, MORBIDITY_MERGE[t]), 0)
                pairs.append((v, p))
            if len(pairs) < MIN_MUN:
                continue
            total_pop = sum(p for _, p in pairs)
            if not total_pop:
                continue
            estimate = sum(v * p for v, p in pairs) / total_pop
            kind = "взвешенное среднее"
        else:
            continue
        checked += 1
        udm = g["udm"]
        diff = estimate - udm
        pct = diff / udm * 100 if udm else 0.0
        rel = TOL_REL_MORBIDITY if section == "morbidity" else TOL_REL
        tol = max(rel * abs(udm), FLOORS[unit])
        if abs(diff) > tol:
            error_pct = 12.0 if section == "morbidity" else 3 * rel * 100
            severity = "error" if abs(pct) > error_pct else "warning"
            issues.append({
                "indicator": icode, "year": year, "age": age, "sex": sex,
                "kind": kind, "estimate": estimate, "udm": udm,
                "diff": diff, "pct": pct, "severity": severity,
                "n_mun": len(g["mun"]),
            })
    return checked, issues


def write_report(checked: int, issues: list[dict], path: Path) -> None:
    lines = [
        "# Валидация сумм (территории против Удмуртии)",
        "",
        f"- проверено групп «показатель × год × возраст × пол»: {checked}",
        f"- расхождений: {len(issues)} "
        f"(error: {sum(1 for i in issues if i['severity'] == 'error')}, "
        f"warning: {sum(1 for i in issues if i['severity'] == 'warning')})",
        "",
        "Метод: абсолютные показатели — сумма городов и районов; ставки на всё "
        "население — взвешенное по численности среднее. Допуск max(0,5 %, "
        "абсолютный порог); error — превышение трёх допусков.",
        "",
        "| Показатель | Год | Возраст | Пол | Метод | Оценка | Удмуртия | Отклонение | % | Уровень |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for i in sorted(issues, key=lambda x: (x["severity"] != "error", x["indicator"], x["year"])):
        lines.append(
            f"| {i['indicator']} | {i['year']} | {i['age']} | {i['sex']} | {i['kind']} "
            f"| {i['estimate']:.1f} | {i['udm']:.1f} | {i['diff']:+.1f} | {i['pct']:+.2f} | {i['severity']} |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(conn: sqlite3.Connection | None = None) -> dict:
    own = conn is None
    if own:
        conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM validation_issue WHERE code = 'sum_mismatch'")
    checked, issues = run_checks(conn)
    for i in issues:
        sid = conn.execute(
            "SELECT id FROM source_document WHERE year = ? ORDER BY id DESC LIMIT 1",
            (i["year"],),
        ).fetchone()
        conn.execute(
            "INSERT INTO validation_issue (source_id, table_index, severity, code, message) VALUES (?,?,?,?,?)",
            (
                sid[0] if sid else None, None, i["severity"], "sum_mismatch",
                f"{i['indicator']} {i['year']} ({i['age']}, {i['sex']}): {i['kind']} "
                f"{i['estimate']:.1f} против Удмуртии {i['udm']:.1f} "
                f"({i['pct']:+.2f} %, территорий {i['n_mun']})",
            ),
        )
    conn.commit()
    REPORTS_DIR.mkdir(exist_ok=True)
    write_report(checked, issues, REPORTS_DIR / "sums.md")
    if own:
        conn.close()
    return {"checked": checked, "issues": len(issues),
            "errors": sum(1 for i in issues if i["severity"] == "error")}


if __name__ == "__main__":
    print(main())
