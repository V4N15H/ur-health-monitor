"""Тесты этапа 5–6: интегральный индекс, светофор, структура, импорт."""
from __future__ import annotations

import shutil
import sqlite3

import pytest
from fastapi.testclient import TestClient

from etl.common import DB_PATH, DOCX_DIR

pytestmark = pytest.mark.skipif(not DB_PATH.exists(), reason="БД не собрана")


@pytest.fixture(scope="module")
def client():
    from backend.app.main import app
    return TestClient(app)


def test_health_index(client):
    r = client.get("/api/index", params={"year": 2024})
    assert r.status_code == 200
    items = r.json()["items"]
    assert len(items) == 30
    assert items[0]["rank"] == 1
    assert all(0 <= i["index"] <= 100 for i in items if i["index"] is not None)
    first = items[0]
    assert set(first["subindexes"]) == {"demography", "mortality", "morbidity"}


def test_dashboard_threshold_status(client):
    r = client.get("/api/dashboard", params={"year": 2024})
    kpis = r.json()["kpis"]
    statuses = {k["threshold_status"] for k in kpis}
    assert statuses <= {"green", "yellow", "red", None}
    assert "green" in statuses or "yellow" in statuses or "red" in statuses


def test_structure(client):
    m = client.get("/api/structure", params={"year": 2024, "kind": "mortality"}).json()
    assert m["items"][0]["value"] > 0
    assert not m["items"][0]["name"].startswith("Структура")
    g = client.get("/api/structure", params={"year": 2024, "kind": "morbidity"}).json()
    assert len(g["items"]) >= 13
    assert client.get("/api/structure", params={"year": 2024, "kind": "x"}).status_code == 400


def test_import_auth(client):
    assert client.get("/api/import").status_code == 200
    r = client.post("/api/import?year=2020", files={"file": ("x.docx", b"fake")})
    assert r.status_code == 403
    r = client.post(
        "/api/import?year=2020",
        files={"file": ("x.docx", b"fake")},
        headers={"X-Admin-Token": "wrong"},
    )
    assert r.status_code == 403


def test_import_real_edition(client, tmp_path, monkeypatch):
    """Повторный импорт выпуска 2020 на копии БД: новая редакция с высшим приоритетом."""
    tmp_db = tmp_path / "test.sqlite"
    shutil.copy(DB_PATH, tmp_db)
    monkeypatch.setattr("backend.app.core.db.DB_PATH", tmp_db)

    src = DOCX_DIR / "2C_2020.docx"
    with src.open("rb") as fh:
        r = client.post(
            "/api/import?year=2020",
            files={"file": ("2C_2020.docx", fh.read())},
            headers={"X-Admin-Token": "admin-demo"},
        )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["facts_loaded"] > 8000
    assert body["tables_parsed"] > 100

    conn = sqlite3.connect(tmp_db)
    prio = conn.execute(
        "SELECT MAX(priority) FROM source_document WHERE id = ?", (body["source_id"],)
    ).fetchone()[0]
    max_other = conn.execute(
        "SELECT MAX(priority) FROM source_document WHERE id != ?", (body["source_id"],)
    ).fetchone()[0]
    assert prio > max_other, "новая редакция должна иметь наивысший приоритет"
    # v_current_fact не задваивает строки после реимпорта
    dup = conn.execute(
        """SELECT COUNT(*) FROM (
             SELECT indicator_id, territory_id, year, age_group_id, sex, COUNT(*) c
             FROM v_current_fact GROUP BY 1,2,3,4,5 HAVING c > 1)"""
    ).fetchone()[0]
    assert dup == 0
    conn.close()

    upload = DOCX_DIR.parent / "uploads" / "2020_2C_2020.docx"
    upload.unlink(missing_ok=True)
