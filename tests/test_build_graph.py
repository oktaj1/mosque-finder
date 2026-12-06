"""Checks for tools/build_graph.py (the on-phone walking network). Run: python3 -m unittest discover tests"""
import heapq
import json
import math
import unittest
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
CITY = "gjilan"
GRAPH = DATA / CITY / "walk-graph.json"


def decode(path=GRAPH):
    g = json.loads(path.read_text(encoding="utf-8"))
    n = len(g["n"]) // 2
    lat, lon, y, x = [0.0] * n, [0.0] * n, 0, 0
    for i in range(n):
        y += g["n"][2 * i]
        x += g["n"][2 * i + 1]
        lat[i], lon[i] = g["o"][0] + y / g["q"], g["o"][1] + x / g["q"]
    adj = [[] for _ in range(n)]
    m_lat, m_lon = 111320, 111320 * math.cos(math.radians(g["o"][0]))
    for w in g["w"]:
        a = w[0]
        for d in w[1:]:
            b = a + d
            dist = math.hypot((lat[a] - lat[b]) * m_lat, (lon[a] - lon[b]) * m_lon)
            adj[a].append((b, dist))
            adj[b].append((a, dist))
            a = b
    return lat, lon, adj


class WalkGraphTest(unittest.TestCase):
    GRAPH = GRAPH
    BOUNDS = ((42.3, 42.6), (21.3, 21.65))

    @classmethod
    def setUpClass(cls):
        cls.lat, cls.lon, cls.adj = decode(cls.GRAPH)

    def test_small_enough_for_phones(self):
        self.assertLess(self.GRAPH.stat().st_size, 900 * 1024)

    def test_points_are_around_gjilan(self):
        (la0, la1), (lo0, lo1) = self.BOUNDS
        self.assertTrue(all(la0 < v < la1 for v in self.lat))
        self.assertTrue(all(lo0 < v < lo1 for v in self.lon))

    def test_network_is_fully_connected(self):
        seen, stack = {0}, [0]
        while stack:
            for v, _ in self.adj[stack.pop()]:
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        self.assertEqual(len(seen), len(self.adj))

    def test_route_is_never_shorter_than_straight_line(self):
        m_lat, m_lon = 111320, 111320 * math.cos(math.radians(42.46))
        for s, t in ((0, len(self.adj) // 2), (10, len(self.adj) - 1)):
            dist, pq = {s: 0.0}, [(0.0, s)]
            while pq:
                d, u = heapq.heappop(pq)
                if u == t:
                    break
                if d > dist[u]:
                    continue
                for v, w in self.adj[u]:
                    if d + w < dist.get(v, 1e18):
                        dist[v] = d + w
                        heapq.heappush(pq, (d + w, v))
            straight = math.hypot((self.lat[s] - self.lat[t]) * m_lat, (self.lon[s] - self.lon[t]) * m_lon)
            self.assertGreaterEqual(dist[t] + 1e-6, straight)


class PrishtinaWalkGraphTest(WalkGraphTest):
    GRAPH = DATA / "prishtina" / "walk-graph.json"
    BOUNDS = ((42.5, 42.8), (21.0, 21.35))


if __name__ == "__main__":
    unittest.main()
