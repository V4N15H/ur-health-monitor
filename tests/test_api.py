"""Тесты REST API (backend/app) через TestClient на собранной БД."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from etl.common import DB_PATH

pytestmark = pytest.mark.skipif(not DB_PATH.exists(), reason="БД не собрана")


@pytest.fixture(scope="module")
def client():
    from backend.app.main import app
    return TestClient(app)


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_meta_territories(client):
    items = client.get("/api/meta/territories").json()["items"]
    assert len(items) == 36
    mun = [t for t in items if t["kind"] in ("city", "district")]
    assert len(mun) == 30


def test_meta_indicators_filter(client):
    items = client.get("/api/meta/indicators", params={"section": "demography"}).json()["items"]
    assert items and all(i["section"] == "demography" for i in items)


def test_meta_periods(client):
    assert client.get("/api/meta/periods").json()["years"] == list(range(2015, 2025))


def test_facts_series(client):
    r = client.get("/api/facts", params={"indicator": "DEM.BIRTH", "territory": "UDM"})
    assert r.status_code == 200
    series = {p["year"]: p["value"] for p in r.json()["series"]}
    assert series[2015] == 14.6
    assert series[2018] == 10.9  # год из текстового слоя PDF
    assert series[2024] == 8.0


def test_facts_404(client):
    assert client.get("/api/facts", params={"indicator": "NOPE"}).status_code == 404


def test_dashboard(client):
    r = client.get("/api/dashboard", params={"year": 2024})
    assert r.status_code == 200
    kpis = {k["code"]: k for k in r.json()["kpis"]}
    assert len(kpis) == 11
    assert kpis["DEM.BIRTH"]["value"] == 8.0
    assert kpis["MORT.INJURY"]["prev_value"] == 131.3
    assert kpis["MORT.INJURY"]["delta_pct"] == 65.6


def test_ranking(client):
    r = client.get("/api/ranking", params={"indicator": "MORT.CVD", "year": 2024})
    items = r.json()["items"]
    assert len(items) == 30
    assert items[0]["name"] == "Ярский" and items[0]["value"] == 882.3
    assert [i["rank"] for i in items] == list(range(1, 31))


def test_profile(client):
    r = client.get("/api/territories/IZHEVSK/profile", params={"year": 2024})
    assert r.status_code == 200
    body = r.json()
    assert body["territory"]["name"] == "г. Ижевск"
    kpis = {k["code"]: k for k in body["kpis"]}
    assert kpis["DEM.BIRTH"]["rank_total"] == 30


def test_compare(client):
    r = client.get("/api/compare", params={
        "indicator": "DEM.BIRTH", "territories": "UDM,IZHEVSK,RF"})
    series = r.json()["series"]
    assert set(series) == {"UDM", "IZHEVSK", "RF"}
    assert len(series["UDM"]) == 10


def test_forecast(client):
    r = client.get("/api/forecast", params={"indicator": "DEM.BIRTH", "ahead": 2})
    body = r.json()
    assert body["method"] == "linear_trend"
    years = [f["year"] for f in body["forecast"]]
    assert years == [2025, 2026]
    # рождаемость снижается — прогноз ниже последнего факта
    assert body["forecast"][-1]["value"] < 8.0
    assert body["rmse"] >= 0


def test_export_xlsx(client):
    r = client.get("/api/export.xlsx", params={"indicator": "DEM.BIRTH", "territories": "UDM"})
    assert r.status_code == 200
    assert r.content[:2] == b"PK"  # zip-сигнатура xlsx
    assert "spreadsheetml" in r.headers["content-type"]
