#!/usr/bin/env python3
"""Download the walkable street and path network around Gjilan from OpenStreetMap into data/roads-raw.json.

Used to build the on-phone walking router (tools/build_graph.py). Run again to pick up map edits:
  python3 tools/fetch_roads.py && python3 tools/build_graph.py
"""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

CENTER = (42.4635, 21.4694)
RADIUS_M = 12000   # a bit wider than the mosque area so routes at the edge still work
ENDPOINT = "https://overpass-api.de/api/interpreter"
OUT = Path(__file__).resolve().parent.parent / "data" / "roads-raw.json"
WALKABLE = "footway|path|pedestrian|steps|living_street|residential|service|unclassified|tertiary|tertiary_link|secondary|secondary_link|primary|primary_link|trunk|trunk_link|track|cycleway|road|bridleway"

QUERY = f"""
[out:json][timeout:180];
way["highway"~"^({WALKABLE})$"]["foot"!~"^(no|private)$"]["access"!~"^(no|private)$"](around:{RADIUS_M},{CENTER[0]},{CENTER[1]});
(._;>;);
out skel qt;
"""


def main() -> None:
    body = urllib.parse.urlencode({"data": QUERY}).encode()
    for attempt in range(3):
        try:
            req = urllib.request.Request(ENDPOINT, data=body, headers={"User-Agent": "mosque-finder/0.1"})
            with urllib.request.urlopen(req, timeout=240) as res:
                data = json.loads(res.read())
            break
        except Exception as err:
            if attempt == 2:
                raise
            wait = 10 * 2 ** attempt
            print(f"Overpass error ({err}); retrying in {wait}s")
            time.sleep(wait)
    OUT.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    ways = sum(1 for e in data["elements"] if e["type"] == "way")
    nodes = sum(1 for e in data["elements"] if e["type"] == "node")
    print(f"Saved {OUT} ({ways} ways, {nodes} nodes, {OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
