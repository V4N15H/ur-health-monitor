"""Дополнительное извлечение из PDF-выпусков (текстовый слой pdftotext -table)."""
from __future__ import annotations

import re
import sqlite3
from datetime import datetime
from pathlib import Path

from .common import DB_PATH
from .init_db import connect, register_source
from .parse import Fact

NUM_RE = re.compile(r"^-?\d+(?:[.,]\d+)?$")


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


def population_facts(text_path: Path, year: int) -> list[Fact]:
    lines = [ln.rstrip() for ln in text_path.read_text(encoding="utf-8", errors="replace").splitlines()]
    start = None
    for i, line in enumerate(lines):
        if "Численность населения Удмуртской Республики" in line and "..." not in line:
            start = i
            break
    if start is None:
        return []
    header_year = year
    for line in lines[start:start + 30]:
        m = re.search(r"На\s+0?1[.\s]0?1[.\s](20\d{2})", line)
        if m:
            header_year = int(m.group(1))
            break
    facts = []
    for line in lines[start:start + 80]:
        if "Основные демографические" in line:
            break
        label, vals = tail_values(line, 6)
        if not label or not vals:
            continue
        from .common import match_territory

        code = match_territory(label)
        if not code:
            continue
        mapping = [
            (header_year, "all", "all"),
            (header_year, "ch17", "all"),
            (header_year, "wa", "all"),
            (header_year, "all", "f"),
            (header_year, "women1549", "f"),
            (header_year + 1, "all", "all"),
        ]
        for raw, (yr, age, sex) in zip(vals, mapping):
            value, status = parse_num(raw)
            facts.append(Fact("POP", code, yr, age, sex, value, status, "чел.", 0))
    return facts


def load(conn: sqlite3.Connection, year: int, text_path: Path, file_name: str) -> int:
    facts = population_facts(text_path, year)
    if not facts:
        return 0
    source_id = register_source(conn, year, file_name, edition="pdf-text")
    ind_ids = {r[0]: r[1] for r in conn.execute("SELECT code, id FROM indicator")}
    terr_ids = {r[0]: r[1] for r in conn.execute("SELECT code, id FROM territory")}
    age_ids = {r[0]: r[1] for r in conn.execute("SELECT code, id FROM age_group")}
    rows = []
    for f in facts:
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
    conn.execute(
        "UPDATE source_document SET status='loaded', imported_at=? WHERE id=?",
        (datetime.now().isoformat(timespec="seconds"), source_id),
    )
    conn.commit()
    return len(rows)


if __name__ == "__main__":
    import sys

    conn = connect(DB_PATH)
    year = int(sys.argv[1])
    text_path = Path(sys.argv[2])
    name = sys.argv[3]
    n = load(conn, year, text_path, name)
    print("loaded", n)
    conn.close()
