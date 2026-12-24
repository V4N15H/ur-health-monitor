"""Запуск загрузки всех сконвертированных сборников."""
from .common import DB_PATH, DOCX_DIR
from .init_db import connect
from .load import main
from .pdf_2018 import build as build_2018
from .pdf_2018 import load as load_2018
from .pdf_extra import load as load_pdf

FILES = {
    2015: "2C_2015.docx",
    2016: "2C_2016.docx",
    2017: "2C_2017.docx",
    2020: "2C_2020.docx",
    2021: "2C_2021.docx",
    2022: "2C_2022.docx",
    2023: "2C_2023.docx",
    2024: "2C_2024.docx",
}

if __name__ == "__main__":
    DB_PATH.unlink(missing_ok=True)
    main([(DOCX_DIR / name, year) for year, name in sorted(FILES.items())])
    conn = connect(DB_PATH)
    for year, name in ((2018, "2C_2018_table.txt"), (2019, "2C_2019_table.txt")):
        n = load_pdf(conn, year, DOCX_DIR.parent / name, name)
        print(f"{year} PDF population: {n}")
    facts = build_2018(DOCX_DIR.parent / "2C_2018_table.txt")
    print(f"2018 PDF parsed: {len(facts)}")
    print(f"2018 PDF loaded: {load_2018(conn, facts)}")
    from .mark_issues import main as mark
    mark(conn)
    from .validate import main as validate
    stats = validate(conn)
    print(f"validation: {stats['checked']} groups, {stats['issues']} issues ({stats['errors']} errors)")
    from .fill_thresholds import main as fill_thresholds
    print("thresholds:", fill_thresholds(conn))
    conn.close()
