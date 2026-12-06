#!/usr/bin/env python3
"""Turn data/<city>/osm-raw.json (+ your corrections in data/<city>/names.csv) into data/<city>/mosques.json.

Mosques without a name on OpenStreetMap get an automatic label from the nearest village or
neighbourhood, e.g. "Xhami, Velekincë". To use a real name, fill in the your_name_sq column of
data/<city>/names.csv (your_name_en is optional) and run:  python3 tools/build_data.py
"""
import csv
import json
import math
from pathlib import Path

import cities as city_list



def km(a: tuple, b: tuple) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def point(e: dict) -> tuple:
    if "lat" in e:
        return (e["lat"], e["lon"])
    return (e["center"]["lat"], e["center"]["lon"])


def clean(s: str) -> str:
    return " ".join(s.replace("''", '"').split()).strip()


def build(city) -> None:
    folder = city_list.folder(city)
    RAW, NAMES, OUT = folder / "osm-raw.json", folder / "names.csv", folder / "mosques.json"
    CENTER, CITY_RADIUS_KM = tuple(city["center"]), float(city["core_km"])
    raw = json.loads(RAW.read_text(encoding="utf-8"))["elements"]
    mosques = [e for e in raw if e.get("tags", {}).get("amenity") == "place_of_worship"]
    places = [e for e in raw if "place" in e.get("tags", {}) and e["tags"].get("name")]

    overrides = {}
    if NAMES.exists():
        with NAMES.open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                sq, en = row.get("your_name_sq", "").strip(), row.get("your_name_en", "").strip()
                if sq or en:
                    overrides[row["osm_id"]] = (sq, en)

    out = []
    for e in mosques:
        t, p = e.get("tags", {}), point(e)
        oid = f"{e['type']}/{e['id']}"
        d_center = km(CENTER, p)
        # nearest place label: neighbourhoods inside the city, villages outside
        in_city = d_center <= CITY_RADIUS_KM
        kinds = ("suburb", "neighbourhood", "quarter") if in_city else ("village", "hamlet", "town", "suburb", "neighbourhood")
        cands = [(km(p, point(pl)), pl["tags"].get("name:sq") or pl["tags"]["name"]) for pl in places if pl["tags"]["place"] in kinds]
        cands.sort()
        place = cands[0][1] if cands and cands[0][0] <= (1.2 if in_city else 2.5) else city["name_sq"]
        osm_name = clean(t.get("name:sq") or t.get("name") or "")
        if oid in overrides:
            sq, en = overrides[oid]
            name_sq, name_en, source = sq or en, en or sq, "you"
        elif osm_name:
            name_sq, name_en, source = osm_name, clean(t.get("name:en") or osm_name), "osm"
        else:
            name_sq, name_en, source = f"Xhami, {place}", f"Mosque, {place}", "auto"
        out.append({"id": oid, "city": city["id"], "lat": round(p[0], 6), "lon": round(p[1], 6), "name_sq": name_sq, "name_en": name_en,
                    "place": place, "source": source, "street": clean(t.get("addr:street", ""))})
    out.sort(key=lambda m: km(CENTER, (m["lat"], m["lon"])))
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    if not NAMES.exists():
        with NAMES.open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["osm_id", "current_name", "km_from_center", "map_link", "your_name_sq", "your_name_en"])
            for m in out:
                w.writerow([m["id"], m["name_sq"], f"{km(CENTER, (m['lat'], m['lon'])):.1f}",
                            f"https://www.openstreetmap.org/{m['id']}", "", ""])
        print(f"{city['id']}: created {NAMES} for your name corrections")
    counts = {s: sum(1 for m in out if m["source"] == s) for s in ("osm", "auto", "you")}
    print(f"{city['id']}: saved {OUT}: {len(out)} mosques ({counts['osm']} named on the map, {counts['auto']} auto-named, {counts['you']} named by you)")


def main() -> None:
    for city in city_list.load():
        build(city)


if __name__ == "__main__":
    main()
