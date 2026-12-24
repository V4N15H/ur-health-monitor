import sqlite3
from pathlib import Path

db = Path(__file__).resolve().parents[1] / "data" / "db" / "health.sqlite"
conn = sqlite3.connect(db)
for code in ("MORT.INJURY", "MORT.CVD", "MORT.RESP"):
    print(code)
    for row in conn.execute(
        """SELECT f.year, f.value, s.year src, f.table_index
           FROM fact f JOIN indicator i ON i.id=f.indicator_id
           JOIN territory t ON t.id=f.territory_id
           JOIN age_group a ON a.id=f.age_group_id
           JOIN source_document s ON s.id=f.source_id
           WHERE i.code=? AND t.code='UDM' AND a.code='all' AND f.year>=2022
           ORDER BY f.year, s.year""",
        (code,),
    ):
        print("  ", row)
