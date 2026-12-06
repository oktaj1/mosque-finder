#!/usr/bin/env python3
"""Build data/<city>/walk-graph.json, the compact street network the app uses to calculate walking routes on the phone.

Steps: keep crossings and dead ends, simplify the points between them (about 3 m tolerance), keep only the
largest connected network (so a route can always be found), then pack coordinates as small integers.
Run after tools/fetch_roads.py:  python3 tools/build_graph.py
"""
import json
import math
from collections import defaultdict
from pathlib import Path

import cities as city_list

Q = 100000            # 1e-5 degrees, about 1 m
TOLERANCE_M = 3.0
M_PER_DEG_LAT = 111320.0
ORIGIN = (0.0, 0.0)
M_PER_DEG_LON = 111320.0


def xy(p):
    return ((p[1] - ORIGIN[1]) * M_PER_DEG_LON, (p[0] - ORIGIN[0]) * M_PER_DEG_LAT)


def perp(p, a, b):
    (px, py), (ax, ay), (bx, by) = xy(p), xy(a), xy(b)
    dx, dy = bx - ax, by - ay
    if dx == dy == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def simplify(ids, pos):
    """Douglas-Peucker on a chain of node ids; endpoints always kept."""
    if len(ids) < 3:
        return ids
    a, b = pos[ids[0]], pos[ids[-1]]
    i, dmax = 0, -1.0
    for k in range(1, len(ids) - 1):
        d = perp(pos[ids[k]], a, b)
        if d > dmax:
            i, dmax = k, d
    if dmax <= TOLERANCE_M:
        return [ids[0], ids[-1]]
    return simplify(ids[: i + 1], pos)[:-1] + simplify(ids[i:], pos)


def build(city):
    global ORIGIN, M_PER_DEG_LON
    ORIGIN = tuple(city["center"])
    M_PER_DEG_LON = 111320.0 * math.cos(math.radians(ORIGIN[0]))
    folder = city_list.folder(city)
    RAW, OUT = folder / "roads-raw.json", folder / "walk-graph.json"
    els = json.loads(RAW.read_text(encoding="utf-8"))["elements"]
    pos = {e["id"]: (e["lat"], e["lon"]) for e in els if e["type"] == "node"}
    ways = [[n for n in e["nodes"] if n in pos] for e in els if e["type"] == "way"]
    ways = [w for w in ways if len(w) >= 2]
    use = defaultdict(int)
    for w in ways:
        for n in w:
            use[n] += 1
        use[w[0]] += 1
        use[w[-1]] += 1
    # split into chains between crossings, simplify each chain
    chains = []
    for w in ways:
        start = 0
        for k in range(1, len(w)):
            if use[w[k]] > 1 or k == len(w) - 1:
                chains.append(simplify(w[start : k + 1], pos))
                start = k
    # largest connected component
    adj = defaultdict(set)
    for c in chains:
        for a, b in zip(c, c[1:]):
            adj[a].add(b)
            adj[b].add(a)
    seen, best = set(), set()
    for s in adj:
        if s in seen:
            continue
        comp, stack = {s}, [s]
        seen.add(s)
        while stack:
            for nb in adj[stack.pop()]:
                if nb not in seen:
                    seen.add(nb)
                    comp.add(nb)
                    stack.append(nb)
        if len(comp) > len(best):
            best = comp
    chains = [c for c in chains if c[0] in best]
    # pack
    index, flat, prev = {}, [], (0, 0)
    for c in chains:
        for n in c:
            if n not in index:
                index[n] = len(index)
                qy = round((pos[n][0] - ORIGIN[0]) * Q)
                qx = round((pos[n][1] - ORIGIN[1]) * Q)
                flat += [qy - prev[0], qx - prev[1]]
                prev = (qy, qx)
    packed = []
    for c in chains:
        ids = [index[n] for n in c]
        packed.append([ids[0]] + [b - a for a, b in zip(ids, ids[1:])])
    out = {"v": 1, "o": list(ORIGIN), "q": Q, "n": flat, "w": packed}
    OUT.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    segs = sum(len(c) - 1 for c in chains)
    print(f"{city['id']}: saved {OUT}: {len(index)} points, {segs} street segments, {OUT.stat().st_size // 1024} KB "
          f"(kept {len(best)} of {len(adj)} connected points)")


def main():
    for city in city_list.load():
        build(city)


if __name__ == "__main__":
    main()
