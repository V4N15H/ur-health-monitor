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


def cell_text(cell):
    return " ".join(cell.text.replace("\xa0", " ").split())


def main(path: str, out: str, max_rows: int = 3) -> None:
    doc = Document(path)
    recent = []
    items = []
    ti = 0
    for block in iter_blocks(doc):
        if isinstance(block, Paragraph):
            t = block.text.strip()
            if t:
                recent.append(t)
                recent = recent[-3:]
        else:
            rows = len(block.rows)
            cols = len(block.columns)
            header = []
            for r in range(min(max_rows, rows)):
                cells = [cell_text(c) for c in block.rows[r].cells]
                # collapse duplicate merged cells
                compact = []
                for c in cells:
                    if not compact or compact[-1] != c:
                        compact.append(c)
                header.append(compact[:12])
            items.append({
                "index": ti,
                "rows": rows,
                "cols": cols,
                "caption": recent[-1] if recent else "",
                "context": recent[-3:],
                "header": header,
            })
            ti += 1
    Path(out).write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    print("tables:", ti, "->", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
