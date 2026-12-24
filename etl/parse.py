"""Извлечение показателей из сборников 2-С."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

from .common import (
    build_columns,
    extract_year,
    match_age,
    match_cause,
    match_class,
    match_territory,
    parse_value,
)


@dataclass
class Fact:
    indicator: str
    territory: str
    year: int
    age: str
    sex: str
    value: float | None
    status: str
    unit: str
    table_index: int


@dataclass
class RawTable:
    index: int
    caption: str
    context: str
    n_rows: int
    n_cols: int
    grid: list[list[str]]


@dataclass
class ParsedDocument:
    facts: list[Fact] = field(default_factory=list)
    raw_tables: list[RawTable] = field(default_factory=list)
    issues: list[tuple[str, str, str]] = field(default_factory=list)  # severity, code, message


def clean(value: str) -> str:
    return " ".join(value.replace("\xa0", " ").split())


def iter_blocks(doc: Document):
    body = doc.element.body
    for child in body.iterchildren():
        if child.tag == qn("w:p"):
            yield Paragraph(child, doc)
        elif child.tag == qn("w:tbl"):
            yield Table(child, doc)


def table_grid(table: Table) -> list[list[str]]:
    return [[clean(c.text) for c in row.cells] for row in table.rows]


def read_tables(path: Path) -> list[tuple[list[str], list[list[str]]]]:
    doc = Document(str(path))
    recent: list[str] = []
    tables = []
    for block in iter_blocks(doc):
        if isinstance(block, Paragraph):
            text = clean(block.text)
            if text:
                recent.append(text)
                recent = recent[-4:]
        else:
            tables.append((list(recent), table_grid(block)))
            recent = []
    return tables


def classify(context: str, header: str) -> str | None:
    c = context.lower()
    h = header.lower()
    if "младенческая" in h or "материнская" in h or "0-4" in h or "0–4" in h:
        return "demography_child"
    if "перинатальная" in h:
        return "demography_perinatal"
    if "численность населения" in c:
        return "population"
    if "основные демографические показатели" in c and "рождаемость" in h:
        return "demography_main"
    if "распределение числа умерших" in c:
        return "causes_abs"
    if "уровень смертности" in c:
        return "causes_rate"
    if "структура смертности" in c:
        return "causes_share"
    if "смертность населения от некоторых причин" in c:
        return "mort_cvd_resp"
    if "смертность населения от несчастных случаев" in c:
        return "injuries"
    if "общая заболеваемость по территориям" in c:
        return "morb_gen_terr"
    if "первичная заболеваемость по территориям" in c:
        return "morb_prim_terr"
    if "заболеваемость по классам болезней" in c and "классы болезней" in h and "города и районы" not in h:
        return "class_republic"
    if "город" in h and "район" in h and "100 000" in c and "заболеваемость" in c:
        return "class_territory"
    return None


def find_data_start(grid: list[list[str]], kind: str) -> int | None:
    territory_kinds = {
        "population", "demography_main", "demography_child", "demography_perinatal",
        "mort_cvd_resp", "injuries", "morb_gen_terr", "morb_prim_terr", "class_territory",
    }
    for r, row in enumerate(grid):
        if not row:
            continue
        first = row[0].strip()
        second = row[1].strip() if len(row) > 1 else ""
        if kind in territory_kinds:
            if match_territory(first) and any(cell.strip() for cell in row[1:]):
                return r
        elif kind in {"causes_abs", "causes_rate", "causes_share"}:
            if second.lower() == "всего" or re.match(r"^\d+\.?\s*$", first):
                return r
        elif kind == "class_republic":
            if first.lower() == "всего" or second.lower() == "всего":
                return r
    return None


def header_text(grid: list[list[str]], rows: list[int]) -> str:
    parts = []
    for r in rows[:3]:
        parts.extend(grid[r])
    return " ".join(parts)


def age_from_context(context: str) -> str:
    c = context.lower()
    if "всего" in c and ("дети" in c or "взрослые" in c):
        return "all"
    if "до 14" in c:
        return "ch14"
    if "до 17" in c:
        return "ch17"
    if "подрост" in c:
        return "teen"
    if "взросл" in c:
        return "adult"
    return "all"


def class_from_context(context: str) -> str | None:
    for line in reversed(context.split("\n")):
        code = match_class(line)
        if code:
            return code
    return None


def parse_population(grid, header_rows: list[int], data_start: int, src_year, idx) -> list[Fact]:
    facts = []
    for row in grid[data_start:]:
        if not row:
            continue
        code = match_territory(row[0])
        if not code:
            continue
        for c in range(1, len(row)):
            label = " ".join(grid[r][c] for r in header_rows if grid[r][c]).lower()
            value, status = parse_value(row[c])
            if status == "empty":
                continue
            year = extract_year(label) or (src_year if c < 6 else src_year + 1)
            if year < 2014 or year > 2024:
                continue
            if "женщин" in label and ("15-49" in label or "15 49" in label):
                age, sex = "women1549", "f"
            elif "женщин" in label:
                age, sex = "all", "f"
            elif "дети" in label:
                age, sex = "ch17", "all"
            elif "трудоспособ" in label:
                age, sex = "wa", "all"
            else:
                age, sex = "all", "all"
            facts.append(Fact("POP", code, year, age, sex, value, status, "чел.", idx))
    return facts


def parse_territory_table(grid, columns, data_start, kind, idx, class_code=None, mode="GEN") -> list[Fact]:
    facts = []
    for row in grid[data_start:]:
        if not row:
            continue
        code = match_territory(row[0])
        if not code:
            continue
        for col in columns:
            if col.year is None or col.year < 2015 or col.year > 2024:
                continue
            raw = row[col.index] if col.index < len(row) else ""
            value, status = parse_value(raw)
            if status == "empty":
                continue
            label = col.label.lower()
            indicator = None
            age = "all"
            sex = "all"
            unit = ""

            if kind == "demography_main":
                if "трудоспособ" in label:
                    indicator, age, unit = "DEM.DEATH_WA", "wa", "на 1000"
                elif "рождаем" in label:
                    indicator, unit = "DEM.BIRTH", "на 1000"
                elif "естествен" in label:
                    indicator, unit = "DEM.NATURAL", "на 1000"
                elif "смертност" in label:
                    indicator, unit = "DEM.DEATH", "на 1000"
            elif kind == "demography_child":
                if "младенческ" in label:
                    indicator, age, unit = "DEM.INFANT", "infant", "на 1000 родившихся"
                elif "0-4" in label or "0–4" in label:
                    indicator, age, unit = "DEM.U5", "ch4", "на 1000 родившихся"
                elif "детская" in label:
                    indicator, age, unit = "DEM.CHILD17", "ch17", "на 100 000"
                elif "трудоспособ" in label:
                    indicator, age, unit = "DEM.DEATH_WA", "wa", "на 1000"
                elif "материнская" in label:
                    indicator, age, sex, unit = "DEM.MATERNAL", "all", "f", "на 100 000 живых родов"
            elif kind == "demography_perinatal":
                if "перинатальн" in label:
                    indicator, unit = "DEM.PERINATAL", "на 1000"
                elif "мертво" in label:
                    indicator, unit = "DEM.STILLBIRTH", "на 1000"
                elif "неонатальн" in label:
                    indicator, unit = "DEM.EARLY_NEONATAL", "на 1000"
            elif kind == "mort_cvd_resp":
                if "кровообращ" in label:
                    indicator, unit = "MORT.CVD", "на 100 000"
                elif "дыхани" in label:
                    indicator, unit = "MORT.RESP", "на 100 000"
            elif kind == "injuries":
                if "трудоспособ" in label:
                    indicator, age, unit = "MORT.INJURY", "wa", "на 100 000"
                elif "суицид" in label:
                    indicator, unit = "MORT.SUICIDE", "на 100 000"
                else:
                    indicator, age, unit = "MORT.INJURY", "all", "на 100 000"
            elif kind in {"morb_gen_terr", "morb_prim_terr"}:
                indicator = "MORB.GEN" if kind == "morb_gen_terr" else "MORB.PRIM"
                age = col.scope
                unit = "на 1000"
            elif kind == "class_territory":
                if not class_code:
                    continue
                if code in {"UDM", "RF"}:
                    # республиканские значения уже взяты из таблиц по классам,
                    # а РФ там приведена в той же единице (на 1000)
                    continue
                indicator = f"MORB.{mode}.CLASS.{class_code}"
                age = col.scope
                unit = "на 1000"
                value = value / 100 if value is not None else None
            if indicator:
                facts.append(Fact(indicator, code, col.year, age, sex, value, status, unit, idx))
    return facts


def parse_causes(grid, columns, data_start, kind, idx) -> list[Fact]:
    suffix = {"causes_abs": "ABS", "causes_rate": "RATE", "causes_share": "SHARE"}[kind]
    unit = {"causes_abs": "чел.", "causes_rate": "на 100 000", "causes_share": "%"}[kind]
    facts = []
    for row in grid[data_start:]:
        if len(row) < 2:
            continue
        first = row[0].strip()
        cause_text = row[1].strip()
        if not cause_text:
            continue
        if cause_text.lower() != "всего" and not re.match(r"^\d+\.?\s*$", first):
            continue
        cause = match_cause(cause_text)
        if not cause:
            continue
        for col in columns:
            if col.year is None or col.year < 2015 or col.year > 2024:
                continue
            value, status = parse_value(row[col.index] if col.index < len(row) else "")
            if status == "empty":
                continue
            label = col.label.lower()
            sex = "all"
            if "мужчин" in label:
                sex = "m"
            elif "женщин" in label:
                sex = "f"
            facts.append(Fact(
                f"MORT.CAUSE.{cause}.{suffix}", "UDM", col.year, "all", sex, value, status, unit, idx
            ))
    return facts


def parse_class_republic(grid, columns, data_start, kind, context, idx) -> list[Fact]:
    mode = "GEN" if "общая" in context.lower() else "PRIM"
    age = age_from_context(context)
    facts = []
    for row in grid[data_start:]:
        if len(row) < 2:
            continue
        first = row[0].strip()
        second = row[1].strip()
        label = second or first
        if not label or label.lower().startswith("из них"):
            continue
        if label.lower() == "всего":
            # итог по республике уже есть в таблице «заболеваемость по территориям»
            continue
        code = match_class(label)
        if not code:
            continue
        indicator = f"MORB.{mode}.CLASS.{code}"
        for col in columns:
            if col.year is None or col.year < 2015 or col.year > 2024:
                continue
            label_col = col.label.lower()
            if "удмурт" in label_col:
                territory = "UDM"
            elif "рф" in label_col or "российская" in label_col:
                territory = "RF"
            else:
                continue
            value, status = parse_value(row[col.index] if col.index < len(row) else "")
            if status == "empty":
                continue
            facts.append(Fact(indicator, territory, col.year, age, "all", value, status, "на 1000", idx))
    return facts


def parse_document(path: Path, src_year: int) -> ParsedDocument:
    pending_class: str | None = None
    prev_kind: str | None = None
    result = ParsedDocument()
    tables = read_tables(path)
    for idx, (ctx_list, grid) in enumerate(tables):
        if not grid or not grid[0]:
            continue
        context = "\n".join(ctx_list)
        caption = ctx_list[-1] if ctx_list else ""
        result.raw_tables.append(RawTable(
            idx, caption, context, len(grid), len(grid[0]), grid
        ))
        header = header_text(grid, list(range(min(4, len(grid)))))
        kind = classify(context, header)
        if not kind:
            # таблицы «Продолжение» без собственной классифицирующей подписи
            # наследуют вид предыдущей таблицы того же раздела
            if caption.strip().lower().startswith("продолжение") and prev_kind in {
                "causes_abs", "causes_rate", "causes_share",
            }:
                kind = prev_kind
            else:
                continue
        prev_kind = kind
        data_start = find_data_start(grid, kind)
        if data_start is None:
            result.issues.append(("warn", "no_data_start", f"table {idx}: {caption[:80]}"))
            continue
        header_rows = list(range(data_start))
        columns = build_columns(grid, header_rows)

        if kind == "population":
            result.facts.extend(parse_population(grid, header_rows, data_start, src_year, idx))
            continue
        if kind == "class_territory":
            class_code = class_from_context(context)
            mode = "PRIM" if "первичная" in context.lower() else "GEN"
            if class_code:
                pending_class = class_code
            elif mode == "PRIM" and pending_class:
                class_code = pending_class
            else:
                pending_class = None
                continue
            result.facts.extend(parse_territory_table(
                grid, columns, data_start, kind, idx, class_code=class_code, mode=mode
            ))
            continue
        if kind in {"causes_abs", "causes_rate", "causes_share"}:
            result.facts.extend(parse_causes(grid, columns, data_start, kind, idx))
            continue
        if kind == "class_republic":
            result.facts.extend(parse_class_republic(grid, columns, data_start, kind, context, idx))
            continue
        result.facts.extend(parse_territory_table(grid, columns, data_start, kind, idx))

    # В исходных таблицах иногда дублируются колонки (например, шапка «РФ»
    # ошибочно растянута на два столбца). Оставляем первое вхождение.
    seen = set()
    unique_facts = []
    for fact in result.facts:
        key = (fact.indicator, fact.territory, fact.year, fact.age, fact.sex)
        if key in seen:
            continue
        seen.add(key)
        unique_facts.append(fact)
    result.facts = unique_facts
    return result
