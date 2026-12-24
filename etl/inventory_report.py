import json
import sys
from pathlib import Path

src = Path(sys.argv[1])
out = Path(sys.argv[2])
items = json.loads(src.read_text(encoding="utf-8"))
lines = []
for it in items:
    lines.append(f'[{it["index"]:3d}] {it["rows"]}x{it["cols"]}  {it["caption"][:120]}')
    for h in it["header"][:2]:
        lines.append("      " + " | ".join(h)[:400])
out.write_text("\n".join(lines), encoding="utf-8")
print("written", out, len(lines))
