"""Разбор выпуска 2018 г. из текстового слоя PDF (pdftotext -table).

Текстовый слой имеет особенности, которые учитывает этот модуль:
- заголовки секций встречаются дважды: в оглавлении и у самой таблицы —
  поэтому ищутся все вхождения и берётся первое, дающее строки данных;
- подписи территорий и причин переносятся на две строки — соседние
  непустые строки склеиваются, если прямое сопоставление не сработало;
- между таблицей «Уровень смертности» и «Структура смертности» заголовок
  второй в текстовом слое отсутствует: граница — строка «Всего 100,0 …»;
- республиканские таблицы классов болезней отличаются от детальных
  табличек по болезням заголовком «Классы болезней» и строкой возраста.

Не разобрано из-за качества слоя: заболеваемость по классам в разрезе
территорий (детальные таблицы по отдельным болезням).
"""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

from .common import match_cause, match_class, match_territory
from .parse import Fact

NUM_RE = re.compile(r"^-?\d+(?:[.,]\d+)?$")
NOT_VALUE = {"том", "числе", "всего", "населения", "которых", "мужчин", "женщин"}


def is_value(token: str) -> bool:
    t = token.strip().lower()
    return bool(NUM_RE.match(t)) or t in {"-", "–", "—", "н.с.", "н.с", "н.д.", "н.д"}


def tail_values(line: str, n: int):
    tokens = line.split()
    vals = []
    i = len(tokens) - 1
    while i >= 0 and len(vals) < n and is_value(tokens[i]):
        vals.append(tokens[i])
        i -= 1
    if len(vals) != n:
        return None, None
    return " ".join(tokens[: i + 1]).strip(), list(reversed(vals))


def parse_num(raw: str):
    raw = raw.strip().replace(",", ".")
    if raw in {"-", "–", "—"}:
        return 0.0, "zero"
    if raw.lower().startswith("н.с"):
        return None, "not_calculated"
    if raw.lower().startswith("н.д"):
        return None, "no_data"
    try:
        return float(raw), "ok"
    except ValueError:
        return None, "text"


def find_all(lines, needle: str) -> list[int]:
    return [i for i, line in enumerate(lines) if needle in line]


def block_rows(
    lines,
    start: int,
    n: int,
    stop_words=(),
    matcher=match_territory,
    min_rows: int = 0,
    max_rows: int = 80,
):
    """Строки таблицы «территория/причина -> n значений» с конца строки.

    Склеивает перенесённые подписи (pending). Возвращает список
    (matched_code, raw_values, merged_label).
    """
    rows = []
    pending = ""
    stops = [w.lower() for w in stop_words]
    for line in lines[start:]:
        low = line.lower()
        if any(word in low for word in stops):
            break
        label, vals = tail_values(line, n)
        if not label or not vals:
            text = line.strip()
            if text and not all(is_value(t) for t in text.split()):
                pending = f"{pending} {text}".strip()
            continue
        merged = label
        code = matcher(merged)
        if not code and pending:
            merged = f"{pending} {label}".strip()
            code = matcher(merged)
        pending = ""
        if not code:
            continue
        rows.append((code, vals, merged))
        if len(rows) >= max_rows:
            break
    return rows if len(rows) >= min_rows else []


def first_block(lines, needle, n, stop_words=(), matcher=match_territory, min_rows: int = 1):
    """Первое вхождение заголовка, за которым следуют строки данных."""
    for i in find_all(lines, needle):
        rows = block_rows(lines, i + 1, n, stop_words, matcher)
        if len(rows) >= min_rows:
            return rows
    return []


def match_cause_label(label: str):
    label = re.sub(r"^(?:№№|п/п)\s*", "", label.strip())
    label = re.sub(r"^\d+\.?\s*", "", label)
    return match_cause(label)


def match_class_label(label: str):
    label = re.sub(r"^(?:№№|п/п)\s*", "", label.strip())
    label = re.sub(r"^\d+\.?\s*", "", label)
    return match_class(label)


def nums(vals) -> list[float | None]:
    out = []
    for v in vals:
        value, _ = parse_num(v)
        out.append(value)
    return out


def build(text_path: Path, year: int = 2018) -> list[Fact]:
    lines = text_path.read_text(encoding="utf-8", errors="replace").splitlines()
    facts: list[Fact] = []

    def add(code, indicator, age, sex, unit, values):
        for offset, raw in enumerate(values):
            value, status = parse_num(raw)
            facts.append(Fact(indicator, code, year - 1 + offset, age, sex, value, status, unit, 0))

    def add_at(code, indicator, year_value, age, sex, unit, raw):
        value, status = parse_num(raw)
        facts.append(Fact(indicator, code, year_value, age, sex, value, status, unit, 0))

    # --- демография: 4 показателя × 2 года (без изменений) ---
    rows = first_block(lines, "Основные демографические показатели (на 1000 населения)", 8,
                       ["продолжение", "младенческая"])
    for code, vals, _ in rows:
        add(code, "DEM.BIRTH", "all", "all", "на 1000", vals[0:2])
        add(code, "DEM.DEATH", "all", "all", "на 1000", vals[2:4])
        add(code, "DEM.NATURAL", "all", "all", "на 1000", vals[4:6])
        add(code, "DEM.DEATH_WA", "wa", "all", "на 1000", vals[6:8])

    # младенческая, детская, материнская
    rows = first_block(lines, "Младенческая", 6, ["перинатальная"])
    for code, vals, _ in rows:
        add(code, "DEM.INFANT", "infant", "all", "на 1000 родившихся", vals[0:2])
        add(code, "DEM.CHILD17", "ch17", "all", "на 100 000", vals[2:4])
        add(code, "DEM.MATERNAL", "all", "f", "на 100 000 живых родов", vals[4:6])

    # перинатальная, мертворождаемость, ранняя неонатальная
    rows = first_block(lines, "Перинатальная", 6, ["распределение числа умерших"])
    for code, vals, _ in rows:
        add(code, "DEM.PERINATAL", "all", "all", "на 1000", vals[0:2])
        add(code, "DEM.STILLBIRTH", "all", "all", "на 1000", vals[2:4])
        add(code, "DEM.EARLY_NEONATAL", "all", "all", "на 1000", vals[4:6])

    # --- смертность от отдельных причин по территориям ---
    rows = first_block(lines, "Смертность населения от некоторых причин", 4,
                       ["смертность населения от несчастных"])
    for code, vals, _ in rows:
        add(code, "MORT.CVD", "all", "all", "на 100 000", vals[0:2])
        add(code, "MORT.RESP", "all", "all", "на 100 000", vals[2:4])

    rows = first_block(lines, "Смертность населения от несчастных случаев", 6,
                       ["общая заболеваемость"])
    for code, vals, _ in rows:
        add(code, "MORT.INJURY", "all", "all", "на 100 000", vals[0:2])
        add(code, "MORT.INJURY", "wa", "all", "на 100 000", vals[2:4])
        add(code, "MORT.SUICIDE", "all", "all", "на 100 000", vals[4:6])

    # --- причины смерти, республика: абс., уровень, структура ---
    abs_rows = first_block(lines, "Распределение числа умерших (абс.)", 6,
                           ["уровень смертности"], matcher=match_cause_label)
    for cause, vals, _ in abs_rows:
        for sex, sl in (("all", slice(0, 2)), ("m", slice(2, 4)), ("f", slice(4, 6))):
            add("UDM", f"MORT.CAUSE.{cause}.ABS", "all", sex, "чел.", vals[sl])

    # «Уровень смертности» и «Структура смертности» идут подряд без заголовка
    # второй: граница — строка «Всего» со значениями 100,0 (match_cause
    # отбрасывает «Всего», поэтому нужен собственный матчер)
    def match_cause_or_total(label):
        if label.strip().lower() == "всего":
            return "TOTAL"
        return match_cause_label(label)

    raw = first_block(lines, "Уровень смертности (на 100 тыс. населения)", 6,
                      ["смертность населения от некоторых"], matcher=match_cause_or_total)
    rate_rows = []
    share_rows = []
    target = rate_rows
    for cause, vals, _label in raw:
        if cause == "TOTAL":
            values = nums(vals)
            if target is rate_rows and values and all(
                v is not None and abs(v - 100) < 0.5 for v in values
            ):
                target = share_rows
            continue
        target.append((cause, vals))
    for cause, vals in rate_rows:
        for sex, sl in (("all", slice(0, 2)), ("m", slice(2, 4)), ("f", slice(4, 6))):
            add("UDM", f"MORT.CAUSE.{cause}.RATE", "all", sex, "на 100 000", vals[sl])
    for cause, vals in share_rows:
        for sex, sl in (("all", slice(0, 2)), ("m", slice(2, 4)), ("f", slice(4, 6))):
            add("UDM", f"MORT.CAUSE.{cause}.SHARE", "all", sex, "%", vals[sl])

    # --- заболеваемость по территориям: всего/взрослые + дети/подростки ---
    def morb_terr(needle, indicator, extra_stops=()):
        stops = (needle,) + tuple(extra_stops)
        for i in [j for j in find_all(lines, needle) if j > 100]:
            rows6 = block_rows(lines, i + 1, 6, stops)
            if len(rows6) >= 20:
                for code, vals, _ in rows6:
                    add(code, indicator, "ch17", "all", "на 1000", vals[0:2])
                    add(code, indicator, "ch14", "all", "на 1000", vals[2:4])
                    add(code, indicator, "teen", "all", "на 1000", vals[4:6])
                    if code == "RF":
                        break
                continue
            rows4 = block_rows(lines, i + 1, 4, stops)
            if len(rows4) >= 20:
                for code, vals, _ in rows4:
                    add(code, indicator, "all", "all", "на 1000", vals[0:2])
                    add(code, indicator, "adult", "all", "на 1000", vals[2:4])
                    if code == "RF":
                        break

    morb_terr("Общая заболеваемость по территориям", "MORB.GEN",
              extra_stops=("Первичная заболеваемость по территориям",))
    morb_terr("Первичная заболеваемость по территориям", "MORB.PRIM",
              extra_stops=("по классам болезней",))

    # --- заболеваемость по классам болезней, республика ---
    AGE_KEYS = [
        ("всего (дети, взрослые)", "all"),
        ("до 17", "ch17"),
        ("до 14", "ch14"),
        ("15 - 17", "teen"),
        ("подростк", "teen"),
        ("взросл", "adult"),
    ]

    def class_age(lines_after) -> str | None:
        window = " ".join(l.strip() for l in lines_after if l.strip())[:400].lower()
        is_class_table = "классы болезней" in window or "наименование классов" in window
        if not is_class_table or "города и районы" in window:
            return None
        for key, age in AGE_KEYS:
            if key in window:
                return age
        return None

    def morb_classes(needle, mode):
        seen = set()
        for i in find_all(lines, needle):
            low = lines[i].lower()
            if "травматизм" in low:
                continue
            age = class_age(lines[i + 1: i + 14])
            if not age:
                continue
            rows = block_rows(lines, i + 1, 3, [needle, "наименование классов"],
                              matcher=match_class_label, max_rows=25)
            if not rows:
                rows = block_rows(lines, i + 1, 2, [needle, "наименование классов"],
                                  matcher=match_class_label, max_rows=25)
            for cls, vals, _ in rows:
                key = (age, cls)
                if key in seen:
                    continue
                seen.add(key)
                add_at("UDM", f"MORB.{mode}.CLASS.{cls}", year - 1, age, "all", "на 1000", vals[0])
                add_at("UDM", f"MORB.{mode}.CLASS.{cls}", year, age, "all", "на 1000", vals[1])
                if len(vals) == 3:
                    add_at("RF", f"MORB.{mode}.CLASS.{cls}", year, age, "all", "на 1000", vals[2])

    # первичная заболеваемость по классам в выпуске 2018 имеет другой
    # формат («Зарегистрировано впервые») — в текстовом слое неоднозначна,
    # не разбирается; см. пометку validation_issue
    morb_classes("Общая заболеваемость по классам болезней", "GEN")

    return facts


def load(conn: sqlite3.Connection, facts: list[Fact]) -> int:
    source_id = conn.execute(
        "SELECT id FROM source_document WHERE year=2018 ORDER BY id LIMIT 1"
    ).fetchone()[0]
    ind_ids = {r[0]: r[1] for r in conn.execute("SELECT code, id FROM indicator")}
    terr_ids = {r[0]: r[1] for r in conn.execute("SELECT code, id FROM territory")}
    age_ids = {r[0]: r[1] for r in conn.execute("SELECT code, id FROM age_group")}
    rows = []
    for f in facts:
        if f.indicator not in ind_ids or f.territory not in terr_ids or f.age not in age_ids:
            continue
        rows.append((
            ind_ids[f.indicator], terr_ids[f.territory], f.year, age_ids[f.age],
            f.sex, f.value, f.status, f.unit, source_id, 0,
        ))
    conn.executemany(
        """INSERT OR IGNORE INTO fact
           (indicator_id, territory_id, year, age_group_id, sex, value, value_status, unit, source_id, table_index)
           VALUES (?,?,?,?,?,?,?,?,?,?)""",
        rows,
    )
    conn.commit()
    return len(rows)


if __name__ == "__main__":
    conn = sqlite3.connect(Path(__file__).resolve().parents[1] / "data" / "db" / "health.sqlite")
    text = Path(__file__).resolve().parents[1] / "data" / "interim" / "2C_2018_table.txt"
    facts = build(text)
    print("parsed", len(facts))
    print("loaded", load(conn, facts))
    conn.close()
