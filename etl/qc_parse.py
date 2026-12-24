import sys
from collections import Counter, defaultdict
from pathlib import Path

from .parse import parse_document


def main(path: str, year: int) -> None:
    doc = parse_document(Path(path), year)
    by_ind = Counter(f.indicator for f in doc.facts)
    print("tables", len(doc.raw_tables), "facts", len(doc.facts))
    for fam in ("POP", "DEM.", "MORT.CVD", "MORT.RESP", "MORT.INJURY", "MORT.CAUSE", "MORB.GEN", "MORB.PRIM"):
        total = sum(n for code, n in by_ind.items() if code.startswith(fam))
        print(f"{fam:12s} {total}")
    print("\nI00 general by age/territory:")
    sub = [f for f in doc.facts if f.indicator == "MORB.GEN.CLASS.I00_I99"]
    print("  total", len(sub), "ages", Counter(f.age for f in sub))
    print("  territories", len({f.territory for f in sub}))
    print("  years", Counter(f.year for f in sub))
    print("  sample UDM:", [(f.year, f.age, f.value) for f in sub if f.territory == "UDM"][:15])
    print("  sample IZHEVSK:", [(f.year, f.age, f.value) for f in sub if f.territory == "IZHEVSK"][:15])


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
