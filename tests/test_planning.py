"""在项目根目录运行 python -m unittest discover -s tests。"""

import csv
import sys
import tempfile
import unittest
from math import dist
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import library_search as search


class PlanningTests(unittest.TestCase):
    def test_report_and_diameter(self):
        for diameter, margin, expected, counts in [
            (60, 10, 13.1983, (16048, 10003, 7965)),
            (50, 10, 10.2071, (15482, 1879, 872)),
            (60, 6, 13.0811, (16191, 9797, 7775)),
        ]:
            for mode, n in zip(search.MODES, counts):
                with self.subTest(diameter=diameter, margin=margin, mode=mode):
                    trace = []
                    path, length, gap, total = search.plan(
                        True, margin, mode, trace, diameter_cm=diameter
                    )
                    self.assertEqual((path[0], path[-1]), (search.S, search.G))
                    self.assertEqual((trace[0], trace[-1]), (search.S, search.G))
                    self.assertEqual(n, total)
                    self.assertEqual(len(trace), total)
                    self.assertGreaterEqual(gap, margin)
                    self.assertAlmostEqual(length, expected, 4)
                    self.assertAlmostEqual(
                        sum(dist(a, b) for a, b in zip(path, path[1:])) / 20, length
                    )
                    for (x, y), (u, v) in zip(path, path[1:]):
                        self.assertEqual(max(abs(x - u), abs(y - v)), 1)
                        for t in (0, 0.25, 0.5, 0.75, 1):
                            clearance = (
                                search.distance(x + t * (u - x), y + t * (v - y), True)
                                * 5
                                - diameter / 2
                            )
                            self.assertGreaterEqual(clearance + 1e-8, margin)

    def test_equal_expansion(self):
        for mode in search.MODES:
            a, b = [], []
            large = search.plan(True, 5, mode, a)
            small = search.plan(True, 10, mode, b, diameter_cm=50)
            self.assertEqual(a, b)
            self.assertEqual(large[:2], small[:2])
            self.assertAlmostEqual(small[2] - large[2], 5)

    def test_cart_removed(self):
        for mode in search.MODES:
            self.assertEqual(search.plan(False, 10, mode)[1:3], (10.0, 30.0))

    def test_invalid_inputs(self):
        for kwargs in [{"mode": "bad"}, {"diameter_cm": -1}, {"diameter_cm": 220}]:
            with self.assertRaises(ValueError):
                search.plan(True, 10, **kwargs)


class ExportTests(unittest.TestCase):
    def test_export(self):
        import lab_results as lab

        with (
            tempfile.TemporaryDirectory() as temp,
            patch.object(lab, "OUT", Path(temp)),
        ):
            results = lab.compare(True, 10, 50)
            folder = lab.save_run(True, 10, results, 50)
            with (folder / "本次结果.csv").open(encoding="utf-8-sig") as f:
                rows = list(csv.reader(f))
            self.assertEqual([r[1] for r in rows[1:]], ["50"] * 3)
            self.assertEqual(rows[-1][-1], "872")
            self.assertTrue((folder / "三种方法搜索对比.png").is_file())
            self.assertEqual(len(list(folder.glob("*.csv"))), 3)
