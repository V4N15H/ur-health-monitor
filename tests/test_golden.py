"""Эталонные тесты парсера (golden dataset, план §5.3).

Фикстура tests/golden/golden_2020_2022.json содержит значения за 2019–2022 гг.
из выпусков 2020 и 2022 гг.: демография, смертность от травм, смертность
по причинам (абс./уровень/структура), общая и первичная заболеваемость.
Значения выверены по сырым сеткам raw_table и сверены с reports/checks.txt.
Тест заново парсит DOCX и требует полного совпадения — защита от «тихих»
ошибок при дрейфе шаблонов сборников.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from etl.common import DOCX_DIR
from etl.parse import parse_document

GOLDEN_PATH = Path(__file__).parent / "golden" / "golden_2020_2022.json"
GOLDEN = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))


def _cases():
    for source_file, entries in GOLDEN.items():
        for entry in entries:
            yield pytest.param(
                (source_file, entry),
                id=f"{source_file}:{entry['indicator']}:{entry['territory']}:{entry['year']}:{entry['age']}:{entry['sex']}",
            )


@pytest.fixture(scope="module")
def parsed_docs():
    docs = {}
    for source_file in GOLDEN:
        year = int(source_file.split("_")[1].split(".")[0])
        doc = parse_document(DOCX_DIR / source_file, year)
        docs[source_file] = {
            (f.indicator, f.territory, f.year, f.age, f.sex): f for f in doc.facts
        }
    return docs


@pytest.mark.parametrize("case", list(_cases()))
def test_golden_fact(parsed_docs, case):
    source_file, entry = case
    key = (entry["indicator"], entry["territory"], entry["year"], entry["age"], entry["sex"])
    fact = parsed_docs[source_file].get(key)
    assert fact is not None, f"факт не найден: {key}"
    assert fact.status == entry["status"], (
        f"{key}: статус {fact.status}, ожидался {entry['status']}"
    )
    assert fact.unit == entry["unit"], f"{key}: единица {fact.unit}, ожидалась {entry['unit']}"
    if entry["value"] is None:
        assert fact.value is None, f"{key}: значение {fact.value}, ожидался NULL"
    else:
        assert fact.value is not None, f"{key}: значение NULL, ожидалось {entry['value']}"
        assert fact.value == pytest.approx(entry["value"], abs=1e-9), (
            f"{key}: значение {fact.value}, ожидалось {entry['value']}"
        )


def test_golden_coverage():
    """Фикстура должна покрывать оба года обоих выпусков и все блоки данных."""
    assert set(GOLDEN) == {"2C_2020.docx", "2C_2022.docx"}
    for source_file, entries in GOLDEN.items():
        assert len(entries) >= 80, f"{source_file}: слишком мало эталонных записей"
        sections = {e["indicator"].split(".")[0] for e in entries}
        assert sections == {"DEM", "MORT", "MORB"}, f"{source_file}: блоки {sections}"
