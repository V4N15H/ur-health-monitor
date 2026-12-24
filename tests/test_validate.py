"""Тесты слоя валидации сумм (etl/validate.py).

Работают на собранной БД data/db/health.sqlite. Проверяют, что валидация
находит задокументированные расхождения источника и не флагает чистые
показатели.
"""
from __future__ import annotations

import sqlite3

import pytest

from etl.common import DB_PATH, REPORTS_DIR
from etl.validate import main as validate_main


@pytest.fixture(scope="module")
def stats():
    if not DB_PATH.exists():
        pytest.skip("БД не собрана")
    return validate_main()


def _issues():
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT severity, message FROM validation_issue WHERE code = 'sum_mismatch'"
    ).fetchall()
    conn.close()
    return rows


def test_coverage(stats):
    assert stats["checked"] > 200, "проверяется слишком мало групп"


def test_report_written(stats):
    assert (REPORTS_DIR / "sums.md").exists()


def test_clean_indicators_not_flagged(stats):
    """Демография и смертность по территориям сходятся с Удмуртией во всех годах."""
    flagged = {m.split()[0] for _s, m in _issues()}
    for code in ("DEM.BIRTH", "DEM.DEATH", "DEM.NATURAL", "MORT.RESP", "MORT.SUICIDE"):
        assert code not in flagged, f"{code} не должен флагаться"


def test_known_source_artifacts_flagged(stats):
    """Задокументированные артефакты источника должны находиться."""
    messages = [m for _s, m in _issues()]
    assert any(m.startswith("POP 2015 (ch17") for m in messages), \
        "артефакт населения 2015 (0–17) не найден"
    assert any(m.startswith("MORB.GEN.CLASS.A00_B99 2015") for m in messages), \
        "расхождение инфекционных 2015 не найдено"
    assert any(m.startswith("MORT.INJURY 2024") for m in messages), \
        "аномалия травм 2024 не найдена"


def test_idempotent(stats):
    """Повторный запуск не плодит дубликаты."""
    first = len(_issues())
    validate_main()
    assert len(_issues()) == first
