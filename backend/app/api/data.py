"""Данные: факты, дашборд, рейтинг, профиль, сравнение."""
from fastapi import APIRouter, Depends, HTTPException

from ..core.db import get_conn
from ..services.kpi import KPI, kpi_item, municipality_ranks

router = APIRouter(tags=["data"])


def _series(conn, indicator: str, territory: str, year_from: int, year_to: int,
            age: str, sex: str) -> list[dict]:
    rows = conn.execute(
        """SELECT f.year, f.value, f.value_status, f.unit FROM v_current_fact f
           JOIN indicator i ON i.id = f.indicator_id
           JOIN territory t ON t.id = f.territory_id
           JOIN age_group a ON a.id = f.age_group_id
           WHERE i.code = ? AND t.code = ? AND f.year BETWEEN ? AND ?
             AND a.code = ? AND f.sex = ?
           ORDER BY f.year""",
        (indicator, territory, year_from, year_to, age, sex),
    ).fetchall()
    return [dict(r) for r in rows]


@router.get("/facts")
def facts(indicator: str, territory: str = "UDM", year_from: int = 2015,
          year_to: int = 2024, age: str = "all", sex: str = "all", conn=Depends(get_conn)):
    if not conn.execute("SELECT 1 FROM indicator WHERE code = ?", (indicator,)).fetchone():
        raise HTTPException(404, f"показатель {indicator} не найден")
    if not conn.execute("SELECT 1 FROM territory WHERE code = ?", (territory,)).fetchone():
        raise HTTPException(404, f"территория {territory} не найдена")
    return {
        "indicator": indicator, "territory": territory, "age": age, "sex": sex,
        "series": _series(conn, indicator, territory, year_from, year_to, age, sex),
    }


@router.get("/dashboard")
def dashboard(year: int, territory: str = "UDM", conn=Depends(get_conn)):
    if not conn.execute("SELECT 1 FROM territory WHERE code = ?", (territory,)).fetchone():
        raise HTTPException(404, f"территория {territory} не найдена")
    kpis = [kpi_item(conn, code, age, sex, territory, year) for code, age, sex in KPI]
    return {"year": year, "territory": territory, "kpis": kpis}


@router.get("/ranking")
def ranking(indicator: str, year: int, age: str = "all", sex: str = "all",
            conn=Depends(get_conn)):
    items = municipality_ranks(conn, indicator, year, age, sex)
    if not items:
        raise HTTPException(404, "нет данных для рейтинга")
    return {"indicator": indicator, "year": year, "age": age, "sex": sex, "items": items}


@router.get("/territories/{code}/profile")
def profile(code: str, year: int, conn=Depends(get_conn)):
    terr = conn.execute(
        "SELECT code, name, kind, is_aggregate FROM territory WHERE code = ?", (code,)
    ).fetchone()
    if not terr:
        raise HTTPException(404, f"территория {code} не найдена")
    kpis = []
    for ind, age, sex in KPI:
        item = kpi_item(conn, ind, age, sex, code, year)
        if terr["kind"] in ("city", "district") and item["value"] is not None:
            ranks = municipality_ranks(conn, ind, year, age, sex)
            item["rank"] = next((r["rank"] for r in ranks if r["code"] == code), None)
            item["rank_total"] = len(ranks)
        kpis.append(item)
    return {"territory": dict(terr), "year": year, "kpis": kpis}


@router.get("/compare")
def compare(indicator: str, territories: str, year_from: int = 2015,
            year_to: int = 2024, age: str = "all", sex: str = "all", conn=Depends(get_conn)):
    codes = [c.strip() for c in territories.split(",") if c.strip()]
    if not codes:
        raise HTTPException(400, "не заданы территории")
    known = {r[0] for r in conn.execute("SELECT code FROM territory")}
    unknown = [c for c in codes if c not in known]
    if unknown:
        raise HTTPException(404, f"неизвестные территории: {', '.join(unknown)}")
    return {
        "indicator": indicator, "age": age, "sex": sex,
        "series": {c: _series(conn, indicator, c, year_from, year_to, age, sex) for c in codes},
    }
