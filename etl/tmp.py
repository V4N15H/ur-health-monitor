import json
from pathlib import Path

items = json.loads((Path(__file__).resolve().parents[1] / "reports" / "inventory_2020.json").read_text(encoding="utf-8"))
print(len(items))
