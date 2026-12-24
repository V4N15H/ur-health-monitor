import sys
from collections import Counter

from .parse import parse_document


def main(path: str, year: int) -> None:
    doc = parse_document(__import__("pathlib").Path(path), year)
    print("tables:", len(doc.raw_tables), "facts:", len(doc.facts), "issues:", len(doc.issues))
    cnt = Counter(f.indicator for f in doc.facts)
    for code, n in cnt.most_common(30):
        print(f"  {code:40s} {n}")
    print("\nSAMPLES")
    seen = set()
    for f in doc.facts:
        if f.indicator in seen:
            continue
        seen.add(f.indicator)
        if f.indicator.startswith(("POP", "DEM", "MORT.CVD", "MORT.CAUSE.CVD", "MORB.GEN", "MORB.PRIM.CLASS.I00")):
            print(f"  {f.indicator:40s} {f.territory:8s} {f.year} {f.age:8s} {f.sex:3s} {f.value!r} {f.unit}")
    print("\nISSUES")
    for issue in doc.issues[:30]:
        print("  ", issue)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
