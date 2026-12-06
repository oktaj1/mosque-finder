# Xhamitë e Gjilanit (Mosque Finder)

A small web app that shows every mosque around Gjilan, Kosovo on a map and finds the nearest one.
Albanian by default, with an English switch. Installs on phones from the browser ("Add to Home Screen").

## Fix or add mosque names
1. Open `data/names.csv` (Numbers, Excel or Google Sheets).
2. Type the real name in `your_name_sq` (and optionally `your_name_en`). Leave other columns as they are.
3. Run `python3 tools/build_data.py`.

## Refresh mosques and streets from OpenStreetMap
`python3 tools/fetch_osm.py` then `python3 tools/build_data.py`.
Streets for walking routes: `python3 tools/fetch_roads.py` then `python3 tools/build_graph.py`.

## Routes
Walking routes are calculated on the phone from `data/walk-graph.json` (offline, no limits).
Car routes come from the free FOSSGIS OSRM service (routing.openstreetmap.de), which needs internet and is meant for light use.
Missing a mosque? Add it on openstreetmap.org, then refresh.

## Test
`python3 -m unittest discover tests`

## Run locally
`python3 -m http.server 8000` and open http://localhost:8000

Map data © OpenStreetMap contributors, available under the Open Database License (ODbL). The files in `data/` are derived from it and shared under the same license. Map library: Leaflet 1.9.4 (BSD-2).
