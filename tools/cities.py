"""Shared city list for the data tools. Edit data/cities.json to add a city, then run the four tools."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


def load(argv=None):
    """All cities, or only the ids given on the command line (e.g. `python3 tools/fetch_osm.py prishtina`)."""
    cities = json.loads((DATA / "cities.json").read_text(encoding="utf-8"))
    wanted = [a for a in (argv if argv is not None else sys.argv[1:]) if not a.startswith("-")]
    if wanted:
        unknown = set(wanted) - {c["id"] for c in cities}
        if unknown:
            sys.exit(f"Unknown city: {', '.join(sorted(unknown))}. Known: {', '.join(c['id'] for c in cities)}")
        cities = [c for c in cities if c["id"] in wanted]
    for c in cities:
        (DATA / c["id"]).mkdir(parents=True, exist_ok=True)
    return cities


def folder(city):
    return DATA / city["id"]
