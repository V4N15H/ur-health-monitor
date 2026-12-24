import sqlite3
from pathlib import Path

db = Path(__file__).resolve().parents[1] / "data" / "db" / "health.sqlite"
conn = sqlite3.connect(db)
conn.execute("PRAGMA temp_store=MEMORY")
for code, terr, year in (("DEM.NATURAL", "PFO", 2022), ("DEM.DEATH_WA", "UDM", 2023)):
    print(code, terr, year)
    for row in conn.execute(
        """SELECT f.value, s.year, s.file_name, f.table_index
           FROM fact f JOIN indicator i ON i.id=f.indicator_id
           JOIN territory t ON t.id=f.territory_id
           JOIN age_group a ON a.id=f.age_group_id
           JOIN source_document s ON s.id=f.source_id
           WHERE i.code=? AND t.code=? AND f.year=? AND a.code='all' AND f.sex='all'
           ORDER BY s.year""",
        (code, terr, year),
    ):
        print("  ", row)
