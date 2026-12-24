"""Справочники: территории, показатели, периоды."""
from fastapi import APIRouter, Depends

from ..core.db import get_conn

router = APIRouter(tags=["meta"])


@router.get("/meta/territories")
def territories(conn=Depends(get_conn)):
    rows = conn.execute(
        """SELECT code, name, short_name, kind, is_aggregate, sort_order
           FROM territory ORDER BY sort_order"""
    ).fetchall()
    return {"items": [dict(r) for r in rows]}


@router.get("/meta/indicators")
def indicators(section: str | None = None, conn=Depends(get_conn)):
    sql = "SELECT code, name, section, icd_class, measure_type, unit, better_direction FROM indicator"
    args = ()
    if section:
        sql += " WHERE section = ?"
        args = (section,)
    sql += " ORDER BY section, code"
    rows = conn.execute(sql, args).fetchall()
    return {"items": [dict(r) for r in rows]}


@router.get("/meta/periods")
def periods(conn=Depends(get_conn)):
    years = [r[0] for r in conn.execute("SELECT DISTINCT year FROM fact ORDER BY year")]
    return {"years": years}
