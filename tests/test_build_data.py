"""Checks for tools/build_data.py. Run: python3 -m unittest discover tests"""
import csv
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class BuildDataTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copytree(ROOT / "tools", self.tmp / "tools")
        (self.tmp / "data").mkdir()
        shutil.copy(ROOT / "data" / "osm-raw.json", self.tmp / "data" / "osm-raw.json")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def build(self):
        subprocess.run([sys.executable, str(self.tmp / "tools" / "build_data.py")], check=True, capture_output=True)
        return json.loads((self.tmp / "data" / "mosques.json").read_text(encoding="utf-8"))

    def test_every_mosque_has_a_name_and_position(self):
        out = self.build()
        self.assertEqual(len(out), 34)
        for m in out:
            self.assertTrue(m["name_sq"] and m["name_en"])
            self.assertTrue(42.3 < m["lat"] < 42.6 and 21.3 < m["lon"] < 21.6)
            self.assertIn(m["source"], ("osm", "auto", "you"))

    def test_unnamed_mosques_get_place_labels(self):
        out = self.build()
        auto = [m for m in out if m["source"] == "auto"]
        self.assertTrue(auto)
        for m in auto:
            self.assertEqual(m["name_sq"], "Xhami, " + m["place"])
            self.assertEqual(m["name_en"], "Mosque, " + m["place"])

    def test_your_names_override_the_map(self):
        out = self.build()
        target = next(m for m in out if m["source"] == "auto")
        names = self.tmp / "data" / "names.csv"
        rows = list(csv.DictReader(names.open(encoding="utf-8")))
        for r in rows:
            if r["osm_id"] == target["id"]:
                r["your_name_sq"] = "Xhamia e Testit"
        with names.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0].keys())
            w.writeheader()
            w.writerows(rows)
        again = {m["id"]: m for m in self.build()}
        self.assertEqual(again[target["id"]]["name_sq"], "Xhamia e Testit")
        self.assertEqual(again[target["id"]]["name_en"], "Xhamia e Testit")
        self.assertEqual(again[target["id"]]["source"], "you")


if __name__ == "__main__":
    unittest.main()
