"""Подготовка GeoJSON муниципалитетов Удмуртии для карты (план §7.3).

Источники границ:
- GADM 4.1, уровень 2 (районы России): data/geo/gadm41_RUS_2.json — 25 районов.
  Городские округа в GADM — полигоны городских ядер ~1–2 км², непригодные
  для карты муниципалитетов, поэтому не используются.
- OpenStreetMap (Nominatim): границы 5 городских округов —
  Ижевск (relation 954515), Глазов (1186575), Можга (1078857),
  Сарапул (1105125), Воткинск (1027529).

Каждый городской округ вычитается из окружающего района (GADM), получается
ровно 30 непересекающихся полигонов: 5 городов-анклавов + 25 районов.

Результат: data/geo/udmurtia_municipalities.geojson с внутренними кодами
территорий (совпадают с territory.code в БД), упрощённая геометрия.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from shapely.geometry import mapping, shape
from shapely.geometry.polygon import Polygon
from shapely.validation import explain_validity

ROOT = Path(__file__).resolve().parents[1]
GEO_DIR = ROOT / "data" / "geo"
GADM_PATH = GEO_DIR / "gadm41_RUS_2.json"
OUT_PATH = GEO_DIR / "udmurtia_municipalities.geojson"

# NAME_2 GADM -> (код района, русское название)
RAIONS = {
    "Alnashskiyrayon": ("ALNASH", "Алнашский район"),
    "Balezinskiyrayon": ("BALEZINO", "Балезинский район"),
    "Debesskiyrayon": ("DEBESY", "Дебесский район"),
    "Glazovskiyrayon": ("GLAZOVSKY", "Глазовский район"),
    "Grakhovskiyrayon": ("GRAKHOVO", "Граховский район"),
    "Igrinskiyrayon": ("IGRA", "Игринский район"),
    "Kambarskiyrayon": ("KAMBARKA", "Камбарский район"),
    "Karakulinskiyrayon": ("KARAKULINO", "Каракулинский район"),
    "Kezskiyrayon": ("KEZ", "Кезский район"),
    "Kiyasovskiyrayon": ("KIYASOVO", "Киясовский район"),
    "Kiznerskiyrayon": ("KIZNER", "Кизнерский район"),
    "Krasnogorskiyrayon": ("KRASNOGORSKOE", "Красногорский район"),
    "Malopurginskiyrayon": ("MALAYA_PURGA", "Малопургинский район"),
    "Mozhginskiyrayon": ("MOZHGINSKY", "Можгинский район"),
    "Sarapul'skiyrayon": ("SARAPULSKY", "Сарапульский район"),
    "Seltinskiyrayon": ("SELTY", "Селтинский район"),
    "Sharkanskiyrayon": ("SHARKAN", "Шарканский район"),
    "Syumsinskiyrayon": ("SYUMSI", "Сюмсинский район"),
    "Uvinskiyrayon": ("UVINSKY", "Увинский район"),
    "Vavozhskiyrayon": ("VAVOZH", "Вавожский район"),
    "Votkinskiyrayon": ("VOTKINSKY", "Воткинский район"),
    "Yakshur-Bod'inskiyrayon": ("YAKSHUR", "Якшур-Бодьинский район"),
    "Yarskiyrayon": ("YARSKY", "Ярский район"),
    "Yukamenskiyrayon": ("YUKAMEN", "Юкаменский район"),
    "Zav'yalovskiyrayon": ("ZAVYALOVO", "Завьяловский район"),
}

# код города -> (русское название, код района-хозяина, файл с границей OSM)
CITIES = {
    "IZHEVSK": ("г. Ижевск", "ZAVYALOVO", "izhevsk_osm.json"),
    "GLAZOV": ("г. Глазов", "GLAZOVSKY", "glazov_osm.json"),
    "MOZHGA": ("г. Можга", "MOZHGINSKY", "mozhga_osm.json"),
    "SARAPUL": ("г. Сарапул", "SARAPULSKY", "sarapul_osm.json"),
    "VOTKINSK": ("г. Воткинск", "VOTKINSKY", "votkinsk_osm.json"),
}

SIMPLIFY_TOLERANCE = 0.003  # градусы, ~300 м
COORD_DECIMALS = 5
# доля площади города (OSM) внутри GADM-района; ниже — грубое рассогласование
# источников, останавливаем сборку. Сарапул: ~15 % (аэродромный тракт к югу
# от города) GADM относит к Камбарскому району — город обрезается по границе
# района, чтобы разбиение оставалось строго непересекающимся.
MIN_OVERLAP = 0.50


def round_coords(obj, ndigits):
    if isinstance(obj, dict):
        return {k: round_coords(v, ndigits) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [round_coords(v, ndigits) for v in obj]
    if isinstance(obj, (int, float)):
        return round(obj, ndigits)
    return obj


def _holes(geom):
    polys = geom.geoms if geom.geom_type == "MultiPolygon" else [geom]
    return [Polygon(ring) for p in polys for ring in p.interiors]


def main() -> int:
    gadm = json.loads(GADM_PATH.read_text(encoding="utf-8"))
    raions = {}
    for f in gadm["features"]:
        p = f["properties"]
        if "Udmurt" not in p.get("NAME_1", ""):
            continue
        if p["NAME_2"] in RAIONS:
            raions[p["NAME_2"]] = shape(f["geometry"])
    if len(raions) != len(RAIONS):
        print("в GADM не найдены:", sorted(set(RAIONS) - set(raions)))
        return 1

    cities = {}
    for code, (_name, _host, fname) in CITIES.items():
        data = json.loads((GEO_DIR / fname).read_text(encoding="utf-8"))
        cities[code] = shape(data[0]["geojson"])

    print("согласование границ городов (OSM) с районами (GADM):")
    ok = True
    for code, (_name, host, _fname) in CITIES.items():
        gadm_host = raions[next(k for k, v in RAIONS.items() if v[0] == host)]
        overlap = cities[code].intersection(gadm_host).area / cities[code].area
        print(f"  {code} в {host}: {overlap:.2%}")
        if overlap < MIN_OVERLAP:
            ok = False
        # город ограничивается границами района-хозяина: единая версия
        # разбиения (в спорных трактах приоритет у GADM)
        cities[code] = cities[code].intersection(gadm_host)
    if not ok:
        print("границы городов не согласуются с GADM")
        return 1

    polygons = {}  # code -> (name, kind, geometry)
    hosts = {host for (_n, host, _f) in CITIES.values()}
    for gadm_name, (code, ru_name) in RAIONS.items():
        geom = raions[gadm_name]
        if code in hosts:
            city = next(c for c, (_n, h, _f) in CITIES.items() if h == code)
            geom = geom.difference(cities[city])
        polygons[code] = (ru_name, "district", geom)
    for code, (ru_name, _host, _fname) in CITIES.items():
        polygons[code] = (ru_name, "city", cities[code])

    if len(polygons) != 30:
        print("ожидалось 30 единиц, получено", len(polygons))
        return 1

    print("анклавы городов (не пересекают район после вычитания, центр в районе):")
    for code, (ru_name, host, _fname) in CITIES.items():
        city = polygons[code][2]
        host_now = polygons[host][2]
        inter = city.intersection(host_now).area
        pt = city.representative_point()
        gadm_host = raions[next(k for k, v in RAIONS.items() if v[0] == host)]
        inside = gadm_host.covers(pt) or any(h.covers(pt) for h in _holes(gadm_host))
        print(f"  {ru_name} в {polygons[host][0]}: пересечение {inter:.2e} град², центр в районе {inside}")
        if inter >= 1e-6 or not inside:
            print("нарушена структура анклавов")
            return 1

    features = []
    total_area = 0.0
    for code, (name, kind, geom) in sorted(polygons.items()):
        simplified = geom.simplify(SIMPLIFY_TOLERANCE, preserve_topology=True)
        if simplified.is_empty or not simplified.is_valid:
            print(f"{code}: геометрия испорчена упрощением: {explain_validity(simplified)}")
            return 1
        total_area += simplified.area
        features.append({
            "type": "Feature",
            "properties": {"code": code, "name": name, "kind": kind},
            "geometry": round_coords(mapping(simplified), COORD_DECIMALS),
        })

    out = {"type": "FeatureCollection", "features": features}
    OUT_PATH.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    size_kb = OUT_PATH.stat().st_size / 1024
    print(f"единиц: {len(features)}, суммарная площадь: {total_area:.3f} град², файл: {size_kb:.0f} КБ")
    print("written", OUT_PATH)
    return 0


if __name__ == "__main__":
    sys.exit(main())
