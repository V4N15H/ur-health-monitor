import json
import sys
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph


def iter_blocks(doc):
    body = doc.element.body
    for child in body.iterchildren():
        if child.tag == qn("w:p"):
            yield Paragraph(child, doc)
        elif child.tag == qn("w:tbl"):
            yield Table(child, doc)


def clean(s):
    return " ".join(s.replace("\xa0", " ").split())


def grid(table):
    return [[clean(c.text) for c in row.cells] for row in table.rows]


def main(path: str, indices: list[int], out: str) -> None:
    doc = Document(path)
    recent = []
    tables = []
    for block in iter_blocks(doc):
        if isinstance(block, Paragraph):
            t = block.text.strip()
            if t:
                recent.append(t)
                recent = recent[-4:]
        else:
            tables.append((list(recent), grid(block)))
            recent = []
    lines = []
    for i in indices:
        ctx, g = tables[i]
        lines.append("=" * 100)
        lines.append(f"TABLE {i} rows={len(g)} cols={len(g[0]) if g else 0}")
        for c in ctx:
            lines.append("CTX: " + c[:200])
        for r in range(min(7, len(g))):
            lines.append(f"R{r}: " + " || ".join(f"{j}:{v}" for j, v in enumerate(g[r]) if v))
        lines.append("...")
        for r in range(max(0, len(g) - 3), len(g)):
            lines.append(f"R{r}: " + " || ".join(f"{j}:{v}" for j, v in enumerate(g[r]) if v))
    Path(out).write_text("\n".join(lines), encoding="utf-8")
    print("ok", out)


if __name__ == "__main__":
    main(sys.argv[1], [int(x) for x in sys.argv[2].split(",")], sys.argv[3])
