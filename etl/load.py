"""Загрузка разобранных сборников в SQLite."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path

from .common import DB_PATH, REPORTS_DIR
from .init_db import connect, init_db, register_source
from .parse import ParsedDocument, parse_document


def load_document(conn: sqlite3.Connection, path: Path, year: int) -> tuple[int, int]:
    doc = parse_document(path, year)
    source_id = register_source(conn, year, path.name)
    conn.executemany(
        """INSERT INTO raw_table (source_id, table_index, caption, context, n_rows, n_cols, grid_json)
           VALUES (?,?,?,?,?,?,?)""",
        [
            (
                source_id, t.index, t.caption[:500], t.context[:2000],
                t.n_rows, t.n_cols, json.dumps(t.grid, ensure_ascii=False),
            )
            for t in doc.raw_tables
        ],
    )

    ind_ids = {row[0]: row[1] for row in conn.execute("SELECT code, id FROM indicator")}
    terr_ids = {row[0]: row[1] for row in conn.execute("SELECT code, id FROM territory")}
    age_ids = {row[0]: row[1] for row in conn.execute("SELECT code, id FROM age_group")}

    rows = []
    missing = set()
    for f in doc.facts:
        if f.indicator not in ind_ids:
            missing.add(f.indicator)
            continue
        if f.territory not in terr_ids:
            missing.add(f.territory)
            continue
        if f.age not in age_ids:
            missing.add(f.age)
            continue
        rows.append((
            ind_ids[f.indicator], terr_ids[f.territory], f.year, age_ids[f.age],
            f.sex, f.value, f.status, f.unit, source_id, f.table_index,
        ))
    before = conn.total_changes
    conn.executemany(
        """INSERT OR IGNORE INTO fact
           (indicator_id, territory_id, year, age_group_id, sex, value, value_status, unit, source_id, table_index)
           VALUES (?,?,?,?,?,?,?,?,?,?)""",
        rows,
    )
    inserted = conn.total_changes - before

    conn.executemany(
        "INSERT INTO validation_issue (source_id, table_index, severity, code, message) VALUES (?,?,?,?,?)",
        [(source_id, None, sev, code, msg) for sev, code, msg in doc.issues],
    )
    if missing:
        conn.execute(
            "INSERT INTO validation_issue (source_id, table_index, severity, code, message) VALUES (?,?,?,?,?)",
            (source_id, None, "error", "missing_reference", ", ".join(sorted(missing))),
        )
    conn.execute(
        "UPDATE source_document SET status='loaded', imported_at=? WHERE id=?",
        (datetime.now().isoformat(timespec="seconds"), source_id),
    )
    conn.execute(
        """INSERT INTO import_batch (source_id, status, tables_parsed, facts_loaded, started_at, finished_at, log)
           VALUES (?,?,?,?,?,?,?)""",
        (source_id, "ok", len(doc.raw_tables), inserted,
         datetime.now().isoformat(timespec="seconds"),
         datetime.now().isoformat(timespec="seconds"),
         f"facts={len(doc.facts)} inserted={inserted} issues={len(doc.issues)} missing={sorted(missing)}"),
    )
    return len(doc.raw_tables), inserted


def main(files: list[tuple[Path, int]]) -> None:
    conn = connect(DB_PATH)
    init_db(conn)
    total = 0
    for path, year in files:
        tables, facts = load_document(conn, path, year)
        total += facts
        conn.commit()
        print(f"{year}: tables={tables} facts={facts}")
    print("total facts:", total)
    conn.close()


if __name__ == "__main__":
    import sys

    pairs = []
    for arg in sys.argv[1:]:
        path_str, year_str = arg.rsplit("=", 1)
        pairs.append((Path(path_str), int(year_str)))
    main(pairs)
