#!/usr/bin/env python3
"""Download mosques and place names around Gjilan from OpenStreetMap (Overpass API) into data/osm-raw.json.

Run again any time to pick up new map edits:  python3 tools/fetch_osm.py
"""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

CENTER = (42.4635, 21.4694)   # Gjilan city center
RADIUS_M = 10000
ENDPOINT = "https://overpass-api.de/api/interpreter"
OUT = Path(__file__).resolve().parent.parent / "data" / "osm-raw.json"

QUERY = f"""
[out:json][timeout:90];
(
  nwr["amenity"="place_of_worship"]["religion"="muslim"](around:{RADIUS_M},{CENTER[0]},{CENTER[1]});
  node["place"~"^(city|town|village|hamlet|suburb|neighbourhood|quarter)$"](around:{RADIUS_M + 3000},{CENTER[0]},{CENTER[1]});
);
out center tags;
"""


def fetch(retries: int = 3) -> dict:
    body = urllib.parse.urlencode({"data": QUERY}).encode()
    for attempt in range(retries):
        try:
            req = urllib.request.Request(ENDPOINT, data=body, headers={"User-Agent": "mosque-finder/0.1"})
            with urllib.request.urlopen(req, timeout=120) as res:
                return json.loads(res.read())
        except Exception as err:  # network or server busy: back off and retry
            if attempt == retries - 1:
                raise
            wait = 5 * 2 ** attempt
            print(f"Overpass error ({err}); retrying in {wait}s")
            time.sleep(wait)
    raise RuntimeError("unreachable")


def main() -> None:
    data = fetch()
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    mosques = sum(1 for e in data["elements"] if e.get("tags", {}).get("amenity") == "place_of_worship")
    places = sum(1 for e in data["elements"] if "place" in e.get("tags", {}))
    print(f"Saved {OUT} ({mosques} mosques, {places} place names)")


if __name__ == "__main__":
    main()
