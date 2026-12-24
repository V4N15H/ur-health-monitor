PRAGMA foreign_keys = ON;

DROP VIEW IF EXISTS v_current_fact;
DROP TABLE IF EXISTS fact;
DROP TABLE IF EXISTS raw_table;
DROP TABLE IF EXISTS audit_log;
DROP TABLE IF EXISTS user;
DROP TABLE IF EXISTS indicator_mapping;
DROP TABLE IF EXISTS threshold;
DROP TABLE IF EXISTS indicator;
DROP TABLE IF EXISTS age_group;
DROP TABLE IF EXISTS territory;
DROP TABLE IF EXISTS source_document;
DROP TABLE IF EXISTS import_batch;
DROP TABLE IF EXISTS validation_issue;

CREATE TABLE source_document (
    id INTEGER PRIMARY KEY,
    year INTEGER NOT NULL,
    form TEXT NOT NULL DEFAULT '2-C',
    edition TEXT,
    file_name TEXT NOT NULL,
    file_hash TEXT,
    priority INTEGER NOT NULL DEFAULT 100,
    status TEXT NOT NULL DEFAULT 'loaded',
    imported_at TEXT
);

CREATE TABLE territory (
    id INTEGER PRIMARY KEY,
    code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL UNIQUE,
    short_name TEXT,
    kind TEXT NOT NULL CHECK (kind IN ('city','district','region','okrug','country','aggregate')),
    is_aggregate INTEGER NOT NULL DEFAULT 0,
    sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE age_group (
    id INTEGER PRIMARY KEY,
    code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    age_min INTEGER,
    age_max INTEGER
);

CREATE TABLE indicator (
    id INTEGER PRIMARY KEY,
    code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    section TEXT NOT NULL,
    icd_class TEXT,
    measure_type TEXT NOT NULL,
    unit TEXT NOT NULL,
    better_direction TEXT NOT NULL DEFAULT 'neutral',
    methodology TEXT
);

CREATE TABLE fact (
    id INTEGER PRIMARY KEY,
    indicator_id INTEGER NOT NULL REFERENCES indicator(id),
    territory_id INTEGER NOT NULL REFERENCES territory(id),
    year INTEGER NOT NULL,
    age_group_id INTEGER NOT NULL REFERENCES age_group(id),
    sex TEXT NOT NULL DEFAULT 'all' CHECK (sex IN ('all','m','f')),
    value REAL,
    value_status TEXT NOT NULL DEFAULT 'ok',
    unit TEXT NOT NULL,
    source_id INTEGER NOT NULL REFERENCES source_document(id),
    table_index INTEGER,
    UNIQUE (indicator_id, territory_id, year, age_group_id, sex, source_id)
);

CREATE INDEX idx_fact_lookup ON fact (indicator_id, territory_id, year, age_group_id, sex);
CREATE INDEX idx_fact_year ON fact (year);

CREATE TABLE raw_table (
    id INTEGER PRIMARY KEY,
    source_id INTEGER NOT NULL REFERENCES source_document(id),
    table_index INTEGER NOT NULL,
    caption TEXT,
    context TEXT,
    n_rows INTEGER,
    n_cols INTEGER,
    grid_json TEXT NOT NULL,
    UNIQUE (source_id, table_index)
);

CREATE TABLE import_batch (
    id INTEGER PRIMARY KEY,
    source_id INTEGER NOT NULL REFERENCES source_document(id),
    status TEXT NOT NULL,
    tables_parsed INTEGER DEFAULT 0,
    facts_loaded INTEGER DEFAULT 0,
    started_at TEXT,
    finished_at TEXT,
    log TEXT
);

CREATE TABLE validation_issue (
    id INTEGER PRIMARY KEY,
    source_id INTEGER NOT NULL REFERENCES source_document(id),
    table_index INTEGER,
    severity TEXT NOT NULL,
    code TEXT NOT NULL,
    message TEXT
);

CREATE TABLE threshold (
    id INTEGER PRIMARY KEY,
    indicator_id INTEGER NOT NULL REFERENCES indicator(id),
    year_from INTEGER,
    year_to INTEGER,
    comparator TEXT NOT NULL,
    value REAL NOT NULL,
    color TEXT,
    source TEXT
);

CREATE TABLE indicator_mapping (
    id INTEGER PRIMARY KEY,
    source_id INTEGER NOT NULL REFERENCES source_document(id),
    table_caption TEXT,
    raw_label TEXT,
    indicator_id INTEGER NOT NULL REFERENCES indicator(id),
    column_key TEXT,
    transform TEXT,
    valid_from TEXT,
    valid_to TEXT,
    verified_by TEXT
);

CREATE TABLE user (
    id INTEGER PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT,
    role TEXT NOT NULL DEFAULT 'viewer' CHECK (role IN ('admin','analyst','viewer')),
    created_at TEXT
);

CREATE TABLE audit_log (
    id INTEGER PRIMARY KEY,
    user_id INTEGER REFERENCES user(id),
    action TEXT NOT NULL,
    entity TEXT,
    entity_id INTEGER,
    detail TEXT,
    created_at TEXT
);

CREATE VIEW v_current_fact AS
SELECT f.*
FROM fact f
JOIN source_document s ON s.id = f.source_id
WHERE s.status = 'loaded'
  AND s.priority = (
      SELECT MAX(s2.priority)
      FROM fact f2
      JOIN source_document s2 ON s2.id = f2.source_id
      WHERE f2.indicator_id = f.indicator_id
        AND f2.territory_id = f.territory_id
        AND f2.year = f.year
        AND f2.age_group_id = f.age_group_id
        AND f2.sex = f.sex
  );
