"""Общие справочники и утилиты ETL сборников 2-С."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "db" / "health.sqlite"
DOCX_DIR = ROOT / "data" / "interim" / "docx"
REPORTS_DIR = ROOT / "reports"

# ---------------------------------------------------------------------------
# Территории
# ---------------------------------------------------------------------------
CITY_NAMES = ["Ижевск", "Сарапул", "Воткинск", "Глазов", "Можга"]

DISTRICTS = [
    ("ALNASH", "Алнашский"),
    ("BALEZINO", "Балезинский"),
    ("VAVOZH", "Вавожский"),
    ("VOTKINSKY", "Воткинский"),
    ("GLAZOVSKY", "Глазовский"),
    ("GRAKHOVO", "Граховский"),
    ("DEBESY", "Дебесский"),
    ("ZAVYALOVO", "Завьяловский"),
    ("IGRA", "Игринский"),
    ("KAMBARKA", "Камбарский"),
    ("KARAKULINO", "Каракулинский"),
    ("KEZ", "Кезский"),
    ("KIZNER", "Кизнерский"),
    ("KIYASOVO", "Киясовский"),
    ("KRASNOGORSKOE", "Красногорский"),
    ("MALAYA_PURGA", "М.-Пургинский"),
    ("MOZHGINSKY", "Можгинский"),
    ("SARAPULSKY", "Сарапульский"),
    ("SELTY", "Селтинский"),
    ("SYUMSI", "Сюмсинский"),
    ("UVINSKY", "Увинский"),
    ("SHARKAN", "Шарканский"),
    ("YUKAMEN", "Юкаменский"),
    ("YAKSHUR", "Як.-Бодьинский"),
    ("YARSKY", "Ярский"),
]

CITY_CODES = {
    "Ижевск": "IZHEVSK",
    "Сарапул": "SARAPUL",
    "Воткинск": "VOTKINSK",
    "Глазов": "GLAZOV",
    "Можга": "MOZHGA",
}

TERRITORIES = []
for i, name in enumerate(CITY_NAMES):
    TERRITORIES.append({
        "code": CITY_CODES[name],
        "name": f"г. {name}",
        "kind": "city",
        "sort": 10 + i,
    })
for i, (code, name) in enumerate(DISTRICTS):
    TERRITORIES.append({
        "code": code,
        "name": name,
        "kind": "district",
        "sort": 100 + i,
    })

AGGREGATES = [
    {"code": "UDM", "name": "Удмуртия", "kind": "region", "sort": 1},
    {"code": "CITIES", "name": "Всего по городам", "kind": "aggregate", "sort": 2},
    {"code": "DISTRICTS", "name": "Всего по районам", "kind": "aggregate", "sort": 3},
    {"code": "PFO", "name": "Приволжский ФО", "kind": "okrug", "sort": 4},
    {"code": "RF", "name": "Российская Федерация", "kind": "country", "sort": 5},
    {"code": "REPUBLIC_INST", "name": "Респуб. учреждения", "kind": "aggregate", "sort": 6},
]

TERRITORY_ALIASES = {
    # города
    "ижевск": "IZHEVSK", "г ижевск": "IZHEVSK",
    "сарапул": "SARAPUL", "г сарапул": "SARAPUL",
    "воткинск": "VOTKINSK", "г воткинск": "VOTKINSK",
    "глазов": "GLAZOV", "г глазов": "GLAZOV",
    "можга": "MOZHGA", "г можга": "MOZHGA",
    # районы
    "алнашский": "ALNASH",
    "балезинский": "BALEZINO",
    "вавожский": "VAVOZH",
    "воткинский": "VOTKINSKY",
    "глазовский": "GLAZOVSKY",
    "граховский": "GRAKHOVO",
    "дебесский": "DEBESY",
    "завьяловский": "ZAVYALOVO",
    "игринский": "IGRA",
    "камбарский": "KAMBARKA",
    "каракулинский": "KARAKULINO",
    "кезский": "KEZ",
    "кизнерский": "KIZNER",
    "киясовский": "KIYASOVO",
    "красногорский": "KRASNOGORSKOE",
    "м пургинский": "MALAYA_PURGA", "м.-пургинский": "MALAYA_PURGA",
    "малопургинский": "MALAYA_PURGA", "малая пурга": "MALAYA_PURGA",
    "можгинский": "MOZHGINSKY",
    "сарапульский": "SARAPULSKY",
    "селтинский": "SELTY",
    "сюмсинский": "SYUMSI",
    "увинский": "UVINSKY",
    "шарканский": "SHARKAN",
    "юкаменский": "YUKAMEN",
    "як бодьинский": "YAKSHUR", "як.-бодьинский": "YAKSHUR",
    "якшур бодьинский": "YAKSHUR", "якшур-бодьинский": "YAKSHUR",
    "ярский": "YARSKY",
    # агрегаты и ориентиры
    "удмуртия": "UDM", "удмуртия территория": "UDM", "удмуртская республика": "UDM",
    "всего по городам": "CITIES",
    "всего по районам": "DISTRICTS",
    "приволжский фо": "PFO", "приволжск фо": "PFO", "приволжский федеральный округ": "PFO",
    "российская федерация": "RF", "рф": "RF",
    "респуб учреждения": "REPUBLIC_INST", "республиканские учреждения": "REPUBLIC_INST",
}


def norm_name(value: str) -> str:
    value = value.lower().replace("ё", "е").replace("\xa0", " ")
    value = re.sub(r"[.,;:()]", " ", value)
    value = re.sub(r"[-–—]", " ", value)
    value = re.sub(r"\s+", " ", value).strip()
    return value


def match_territory(value: str) -> str | None:
    key = norm_name(value)
    if key in TERRITORY_ALIASES:
        return TERRITORY_ALIASES[key]
    # убрать слово "район" и ведущее "г"
    key2 = re.sub(r"\bрайон\b", "", key).strip()
    key2 = re.sub(r"^г\s+", "", key2).strip()
    if key2 in TERRITORY_ALIASES:
        return TERRITORY_ALIASES[key2]
    return None


# ---------------------------------------------------------------------------
# Возрастные группы
# ---------------------------------------------------------------------------
AGE_GROUPS = [
    ("all", "Все население", None, None),
    ("adult", "Взрослые (18+)", 18, None),
    ("ch17", "Дети 0–17", 0, 17),
    ("ch14", "Дети 0–14", 0, 14),
    ("ch4", "Дети 0–4", 0, 4),
    ("teen", "Подростки 15–17", 15, 17),
    ("wa", "Трудоспособное население", None, None),
    ("women1549", "Женщины 15–49", 15, 49),
    ("infant", "Дети до 1 года", 0, 0),
]

AGE_BY_CODE = {code: name for code, name, *_ in AGE_GROUPS}


def match_age(value: str) -> str:
    v = value.lower()
    if "до 17" in v or "0 17" in v or "0-17" in v:
        return "ch17"
    if "до 14" in v or "0 14" in v or "0-14" in v:
        return "ch14"
    if "подрост" in v or "15 17" in v or "15-17" in v:
        return "teen"
    if "взросл" in v:
        return "adult"
    if "трудоспособ" in v:
        return "wa"
    if "женщин" in v and ("15 49" in v or "15-49" in v):
        return "women1549"
    return "all"


# ---------------------------------------------------------------------------
# Классы болезней (МКБ-10)
# ---------------------------------------------------------------------------
CLASSES = {
    "A00_B99": "Инфекционные и паразитарные болезни",
    "C00_D48": "Новообразования",
    "D50_D89": "Болезни крови и кроветворных органов",
    "E00_E90": "Болезни эндокринной системы",
    "F00_F99": "Психические расстройства",
    "G00_G99": "Болезни нервной системы",
    "H00_H59": "Болезни глаза и его придаточного аппарата",
    "H60_H95": "Болезни уха и сосцевидного отростка",
    "I00_I99": "Болезни системы кровообращения",
    "J00_J99": "Болезни органов дыхания",
    "K00_K93": "Болезни органов пищеварения",
    "L00_L99": "Болезни кожи и подкожной клетчатки",
    "M00_M99": "Болезни костно-мышечной системы и соединительной ткани",
    "N00_N99": "Болезни мочеполовой системы",
    "O00_O99": "Осложнения беременности и родов",
    "P00_P96": "Болезни перинатального периода",
    "Q00_Q99": "Врожденные аномалии",
    "R00_R99": "Неточно обозначенные состояния",
    "S00_T98": "Травмы и отравления",
    "U07": "COVID-19",
}

CLASS_ALIASES = {
    "инфекционные и паразитарные болезни": "A00_B99",
    "онкологические заболевания": "C00_D48",
    "новообразования": "C00_D48",
    "болезни крови и кроветворных органов": "D50_D89",
    "болезни эндокринной системы": "E00_E90",
    "психические расстройства": "F00_F99",
    "болезни нервной системы": "G00_G99",
    "болезни глаза и его придаточного аппарата": "H00_H59",
    "болезни глаза": "H00_H59",
    "болезни уха и сосцевидного отростка": "H60_H95",
    "болезни уха": "H60_H95",
    "болезни системы кровообращения": "I00_I99",
    "болезни органов дыхания": "J00_J99",
    "болезни органов пищеварения": "K00_K93",
    "болезни кожи и подкожной клетчатки": "L00_L99",
    "болезни костно мышечной системы и соединительной ткани": "M00_M99",
    "болезни костно мышечной системы": "M00_M99",
    "болезни мочеполовой системы": "N00_N99",
    "осложнения беременности и родов": "O00_O99",
    "болезни перинатального периода": "P00_P96",
    "врожденные аномалии пороки развития деформации и хромосомные нарушения": "Q00_Q99",
    "врожденные аномалии": "Q00_Q99",
    "неточно обозначенные состояния": "R00_R99",
    "травмы отравления и некоторые другие последствия воздействия внешних причин": "S00_T98",
    "травмы и отравления": "S00_T98",
    "covid 19": "U07",
}


def match_class(value: str) -> str | None:
    key = norm_name(value)
    if key in CLASS_ALIASES:
        return CLASS_ALIASES[key]
    for alias, code in CLASS_ALIASES.items():
        if alias and alias in key:
            return code
    return None


# ---------------------------------------------------------------------------
# Причины смерти
# ---------------------------------------------------------------------------
CAUSES = {
    "INFECT": "Инфекционные и паразитарные болезни",
    "NEOPLASM": "Новообразования",
    "ENDOCRINE": "Болезни эндокринной системы",
    "BLOOD": "Болезни крови и кроветворных органов",
    "MENTAL": "Психические расстройства",
    "NERVOUS": "Болезни нервной системы",
    "EYE": "Болезни глаза и его придаточного аппарата",
    "EAR": "Болезни уха и сосцевидного отростка",
    "CVD": "Болезни системы кровообращения",
    "RESP": "Болезни органов дыхания",
    "DIGEST": "Болезни органов пищеварения",
    "GU": "Болезни мочеполовой системы",
    "PREGNANCY": "Осложнения беременности и родов",
    "SKIN": "Болезни кожи и подкожной клетчатки",
    "MUSCULO": "Болезни костно-мышечной системы",
    "CONGENITAL": "Врожденные аномалии",
    "PERINATAL": "Состояния, возникающие в перинатальном периоде",
    "SYMPTOMS": "Симптомы и неточно обозначенные состояния",
    "INJURY": "Несчастные случаи, отравления и травмы",
    "COVID": "COVID-19",
}


def match_cause(value: str) -> str | None:
    v = norm_name(value)
    if not v or v in {"всего", "из них от", "из них"}:
        return None
    rules = [
        ("инфекционные и паразитарные", "INFECT"),
        ("новообразования", "NEOPLASM"),
        ("болезни эндокринной", "ENDOCRINE"),
        ("болезни крови", "BLOOD"),
        ("психические", "MENTAL"),
        ("болезни нервной", "NERVOUS"),
        ("болезни глаза", "EYE"),
        ("болезни уха", "EAR"),
        ("болезни системы кровообращения", "CVD"),
        ("болезни органов дыхания", "RESP"),
        ("болезни органов пищеварения", "DIGEST"),
        ("болезни мочеполовой", "GU"),
        ("осложнения беременности", "PREGNANCY"),
        ("болезни кожи", "SKIN"),
        ("болезни костно мышечной", "MUSCULO"),
        ("врожденные аномалии", "CONGENITAL"),
        ("состояния возникающие в перинатальном", "PERINATAL"),
        ("симптомы и неточно", "SYMPTOMS"),
        ("несчастные случаи", "INJURY"),
        ("covid", "COVID"),
    ]
    for prefix, code in rules:
        if v.startswith(prefix):
            return code
    return None


# ---------------------------------------------------------------------------
# Числа и годы
# ---------------------------------------------------------------------------
def parse_value(raw: str) -> tuple[float | None, str]:
    if raw is None:
        return None, "empty"
    s = raw.replace("\xa0", " ").strip()
    if not s:
        return None, "empty"
    low = s.lower()
    if low in {"-", "–", "—", "−"}:
        return 0.0, "zero"
    if low.startswith("н.с") or low.startswith("нс"):
        return None, "not_calculated"
    if low.startswith("н.д") or low.startswith("нд"):
        return None, "no_data"
    cleaned = s.replace(" ", "").replace(",", ".").replace("%", "")
    cleaned = cleaned.replace("−", "-")
    try:
        return float(cleaned), "ok"
    except ValueError:
        return None, "text"


def extract_year(text: str) -> int | None:
    m = re.search(r"(?<!\d)(20\d{2})(?!\d)", text)
    if m:
        return int(m.group(1))
    m = re.search(r"01[.\s]01[.\s](\d{2})", text)
    if m:
        return 2000 + int(m.group(1))
    return None


@dataclass
class Column:
    index: int
    label: str
    year: int | None
    scope: str


def build_columns(grid: list[list[str]], header_rows: list[int]) -> list[Column]:
    ncols = len(grid[0]) if grid else 0
    columns: list[Column] = []
    for c in range(ncols):
        parts: list[str] = []
        for r in header_rows:
            t = grid[r][c].strip()
            if t and (not parts or parts[-1] != t):
                parts.append(t)
        label = " ".join(parts).strip()
        year = extract_year(label)
        scope = match_age(label)
        columns.append(Column(c, label, year, scope))
    return columns
