#!/usr/bin/env python3
"""Download the walkable street and path network for each city from OpenStreetMap into data/<city>/roads-raw.json.

Used to build the on-phone walking router (tools/build_graph.py). Run again to pick up map edits:
  python3 tools/fetch_roads.py && python3 tools/build_graph.py
"""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import cities as city_list

EXTRA_KM = 2   # a bit wider than the mosque area so routes at the edge still work
# main server first, then public mirrors when it is busy
ENDPOINTS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
WALKABLE = "footway|path|pedestrian|steps|living_street|residential|service|unclassified|tertiary|tertiary_link|secondary|secondary_link|primary|primary_link|trunk|trunk_link|track|cycleway|road|bridleway"

QUERY = """
[out:json][timeout:180];
way["highway"~"^(WALKABLE)$"]["foot"!~"^(no|private)$"]["access"!~"^(no|private)$"](around:{r},{lat},{lon});
(._;>;);
out skel qt;
"""


def fetch(query: str) -> dict:
    body = urllib.parse.urlencode({"data": query}).encode()
    for attempt in range(6):
        try:
            req = urllib.request.Request(ENDPOINTS[attempt % len(ENDPOINTS)], data=body, headers={"User-Agent": "mosque-finder/0.1"})
            with urllib.request.urlopen(req, timeout=240) as res:
                return json.loads(res.read())
        except Exception as err:
            if attempt == 5:
                raise
            wait = min(60, 10 * 2 ** (attempt // 3))
            print(f"Overpass error ({err}); retrying in {wait}s")
            time.sleep(wait)
    raise RuntimeError("unreachable")


def main() -> None:
    for city in city_list.load():
        lat, lon = city["center"]
        q = QUERY.replace("WALKABLE", WALKABLE).format(r=int((city["radius_km"] + EXTRA_KM) * 1000), lat=lat, lon=lon)
        data = fetch(q)
        out = city_list.folder(city) / "roads-raw.json"
        out.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
        ways = sum(1 for e in data["elements"] if e["type"] == "way")
        nodes = sum(1 for e in data["elements"] if e["type"] == "node")
        print(f"{city['id']}: saved {out} ({ways} ways, {nodes} nodes, {out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
