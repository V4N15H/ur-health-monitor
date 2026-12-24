"""Реестр показателей."""
from __future__ import annotations

from .common import CAUSES, CLASSES

# code, name, section, measure_type, unit, direction
BASE = [
    ("POP", "Численность населения", "population", "population", "чел.", "neutral"),
    ("DEM.BIRTH", "Рождаемость", "demography", "rate", "на 1000", "up"),
    ("DEM.DEATH", "Смертность", "demography", "rate", "на 1000", "down"),
    ("DEM.NATURAL", "Естественный прирост", "demography", "rate", "на 1000", "up"),
    ("DEM.DEATH_WA", "Смертность в трудоспособном возрасте", "demography", "rate", "на 1000", "down"),
    ("DEM.INFANT", "Младенческая смертность (до 1 года)", "demography", "rate", "на 1000 родившихся", "down"),
    ("DEM.U5", "Смертность детей 0–4 лет", "demography", "rate", "на 1000 родившихся", "down"),
    ("DEM.CHILD17", "Детская смертность (до 17 лет)", "demography", "rate", "на 100 000", "down"),
    ("DEM.MATERNAL", "Материнская смертность", "demography", "rate", "на 100 000 живых родов", "down"),
    ("DEM.PERINATAL", "Перинатальная смертность", "demography", "rate", "на 1000", "down"),
    ("DEM.STILLBIRTH", "Мертворождаемость", "demography", "rate", "на 1000", "down"),
    ("DEM.EARLY_NEONATAL", "Ранняя неонатальная смертность", "demography", "rate", "на 1000", "down"),
    ("MORT.CVD", "Смертность от болезней системы кровообращения", "mortality", "rate", "на 100 000", "down"),
    ("MORT.RESP", "Смертность от болезней органов дыхания", "mortality", "rate", "на 100 000", "down"),
    ("MORT.INJURY", "Смертность от несчастных случаев, травм и отравлений", "mortality", "rate", "на 100 000", "down"),
    ("MORT.SUICIDE", "Смертность от суицидов", "mortality", "rate", "на 100 000", "down"),
    ("MORB.GEN", "Общая заболеваемость", "morbidity", "rate", "на 1000", "down"),
    ("MORB.PRIM", "Первичная заболеваемость", "morbidity", "rate", "на 1000", "down"),
]

for code, name in CAUSES.items():
    BASE.append((f"MORT.CAUSE.{code}.ABS", f"Умершие: {name}", "mortality", "absolute", "чел.", "down"))
    BASE.append((f"MORT.CAUSE.{code}.RATE", f"Смертность: {name}", "mortality", "rate", "на 100 000", "down"))
    BASE.append((f"MORT.CAUSE.{code}.SHARE", f"Структура смертности: {name}", "mortality", "share", "%", "neutral"))

for code, name in CLASSES.items():
    BASE.append((f"MORB.GEN.CLASS.{code}", f"Общая заболеваемость: {name}", "morbidity", "rate", "на 1000", "down"))
    BASE.append((f"MORB.PRIM.CLASS.{code}", f"Первичная заболеваемость: {name}", "morbidity", "rate", "на 1000", "down"))

INDICATORS = [
    {
        "code": code,
        "name": name,
        "section": section,
        "measure_type": measure_type,
        "unit": unit,
        "better_direction": direction,
        "icd_class": code.split(".")[-1] if ".CLASS." in code else None,
    }
    for code, name, section, measure_type, unit, direction in BASE
]
