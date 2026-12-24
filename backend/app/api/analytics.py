"""Аналитика: прогноз, интегральный индекс, структура, экспорт в Excel."""
from io import BytesIO

from fastapi import APIRouter, Depends, HTTPException, Response

from ..core.db import get_conn
from ..services.index import compute_index
from ..services.stats import linear_forecast
from .data import _series

router = APIRouter(tags=["analytics"])


@router.get("/index")
def health_index(year: int, conn=Depends(get_conn)):
    """Интегральный индекс здоровья территорий (план §2.4)."""
    items = compute_index(conn, year)
    if not items:
        raise HTTPException(404, "нет данных для расчёта индекса")
    return {
        "year": year,
        "method": "среднее процентильных рангов по KPI с учётом направления; "
                  "субиндексы: демография, смертность, заболеваемость",
        "items": items,
    }


@router.get("/forecast")
def forecast(indicator: str, territory: str = "UDM", ahead: int = 1,
             age: str = "all", sex: str = "all", conn=Depends(get_conn)):
    if not 1 <= ahead <= 3:
        raise HTTPException(400, "ahead: 1..3")
    series = _series(conn, indicator, territory, 2015, 2024, age, sex)
    points = [(r["year"], r["value"]) for r in series if r["value"] is not None]
    result = linear_forecast(points, ahead)
    if result is None:
        raise HTTPException(422, "недостаточно данных для прогноза")
    return {
        "indicator": indicator, "territory": territory, "age": age, "sex": sex,
        "history": [{"year": y, "value": v} for y, v in points],
        **result,
    }


@router.get("/structure")
def structure(year: int, kind: str = "mortality", conn=Depends(get_conn)):
    """Структура смертности (доли причин) или заболеваемости (классы) по Удмуртии."""
    if kind == "mortality":
        rows = conn.execute(
            """SELECT i.code, i.name, f.value FROM v_current_fact f
               JOIN indicator i ON i.id = f.indicator_id
               JOIN territory t ON t.id = f.territory_id
               JOIN age_group a ON a.id = f.age_group_id
               WHERE i.code LIKE 'MORT.CAUSE.%.SHARE' AND f.year = ?
                 AND t.code = 'UDM' AND a.code = 'all' AND f.sex = 'all'
               ORDER BY f.value DESC""",
            (year,),
        ).fetchall()
        items = [
            {"code": r["code"], "name": r["name"].split(": ", 1)[-1], "value": r["value"]}
            for r in rows
        ]
    elif kind == "morbidity":
        rows = conn.execute(
            """SELECT i.code, i.name, f.value FROM v_current_fact f
               JOIN indicator i ON i.id = f.indicator_id
               JOIN territory t ON t.id = f.territory_id
               JOIN age_group a ON a.id = f.age_group_id
               WHERE i.code LIKE 'MORB.GEN.CLASS.%' AND f.year = ?
                 AND t.code = 'UDM' AND a.code = 'all' AND f.sex = 'all'
               ORDER BY f.value DESC""",
            (year,),
        ).fetchall()
        items = [
            {"code": r["code"], "name": r["name"].split(": ", 1)[-1], "value": r["value"]}
            for r in rows
        ]
    else:
        raise HTTPException(400, "kind: mortality | morbidity")
    return {"year": year, "kind": kind, "items": items}


@router.get("/export.xlsx")
def export_xlsx(indicator: str, territories: str = "UDM", year_from: int = 2015,
                year_to: int = 2024, age: str = "all", sex: str = "all",
                conn=Depends(get_conn)):
    from openpyxl import Workbook

    codes = [c.strip() for c in territories.split(",") if c.strip()]
    meta = conn.execute(
        "SELECT name, unit FROM indicator WHERE code = ?", (indicator,)
    ).fetchone()
    if not meta:
        raise HTTPException(404, f"показатель {indicator} не найден")

    wb = Workbook()
    ws = wb.active
    ws.title = indicator[:31]
    ws.append([f"{meta['name']} ({meta['unit']})", ""])
    ws.append(["Год"] + codes)
    series = {c: {r["year"]: r["value"] for r in _series(
        conn, indicator, c, year_from, year_to, age, sex)} for c in codes}
    for year in range(year_from, year_to + 1):
        ws.append([year] + [series[c].get(year) for c in codes])

    buf = BytesIO()
    wb.save(buf)
    return Response(
        content=buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{indicator}_{year_from}_{year_to}.xlsx"'},
    )
