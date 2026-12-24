import json
import sys

items = json.loads(open(sys.argv[1], encoding="utf-8").read())
mode = sys.argv[2] if len(sys.argv) > 2 else "list"
kw = sys.argv[3].lower() if len(sys.argv) > 3 else ""

for it in items:
    cap = it["caption"]
    if mode == "list":
        print(f'{it["index"]:3d} r={it["rows"]:3d} c={it["cols"]:2d} | {cap[:90]}')
    elif kw in (cap + " " + " ".join(it["context"])).lower():
        print("=" * 100)
        print(f'TABLE {it["index"]} rows={it["rows"]} cols={it["cols"]}')
        for c in it["context"]:
            print("  CTX:", c[:160])
        for h in it["header"]:
            print("  HDR:", " || ".join(h))
