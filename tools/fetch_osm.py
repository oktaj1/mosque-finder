#!/usr/bin/env python3
"""Download mosques and place names for each city in data/cities.json from OpenStreetMap (Overpass API)
into data/<city>/osm-raw.json.

Run again any time to pick up new map edits:  python3 tools/fetch_osm.py [city ...]
"""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import cities as city_list

# main server first, then public mirrors when it is busy
ENDPOINTS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]

QUERY = """
[out:json][timeout:90];
(
  nwr["amenity"="place_of_worship"]["religion"="muslim"](around:{r},{lat},{lon});
  node["place"~"^(city|town|village|hamlet|suburb|neighbourhood|quarter)$"](around:{r2},{lat},{lon});
);
out center tags;
"""


def fetch(query: str, retries: int = 6) -> dict:
    body = urllib.parse.urlencode({"data": query}).encode()
    for attempt in range(retries):
        try:
            req = urllib.request.Request(ENDPOINTS[attempt % len(ENDPOINTS)], data=body, headers={"User-Agent": "mosque-finder/0.1"})
            with urllib.request.urlopen(req, timeout=120) as res:
                return json.loads(res.read())
        except Exception as err:  # network or server busy: back off and retry
            if attempt == retries - 1:
                raise
            wait = min(30, 5 * 2 ** (attempt // 3))
            print(f"Overpass error ({err}); retrying in {wait}s")
            time.sleep(wait)
    raise RuntimeError("unreachable")


def main() -> None:
    for city in city_list.load():
        lat, lon = city["center"]
        r = int(city["radius_km"] * 1000)
        data = fetch(QUERY.format(r=r, r2=r + 3000, lat=lat, lon=lon))
        out = city_list.folder(city) / "osm-raw.json"
        out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        mosques = sum(1 for e in data["elements"] if e.get("tags", {}).get("amenity") == "place_of_worship")
        places = sum(1 for e in data["elements"] if "place" in e.get("tags", {}))
        print(f"{city['id']}: saved {out} ({mosques} mosques, {places} place names)")


if __name__ == "__main__":
    main()
