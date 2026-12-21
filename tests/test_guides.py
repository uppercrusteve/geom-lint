import json
import os
import unittest

from geomlint.guides import GuideError, Guides

HERE = os.path.dirname(__file__)
FIX = os.path.join(HERE, "..", "fixtures")


def raw(**over):
    base = {
        "canvas": {"w": 400, "h": 300},
        "columns": [20, 200, 380],
        "rows": [20, 28],
        "baseline": 280,
        "unit": 8,
    }
    base.update(over)
    return base


class GuidesTest(unittest.TestCase):
    def test_loads_fixture(self):
        g = Guides.load(os.path.join(FIX, "guides.json"))
        self.assertEqual(g.width, 1280)
        self.assertEqual(g.baseline, 760)
        self.assertIn(360, g.columns)

    def test_missing_canvas(self):
        with self.assertRaises(GuideError):
            Guides.from_dict({"columns": [1]})

    def test_no_lines(self):
        with self.assertRaises(GuideError):
            Guides.from_dict(raw(columns=[], rows=[]))

    def test_baseline_out_of_range(self):
        with self.assertRaises(GuideError):
            Guides.from_dict(raw(baseline=999))

    def test_tolerance_must_be_positive(self):
        with self.assertRaises(GuideError):
            Guides.from_dict(raw(tolerance=0))

    def test_columns_sorted(self):
        g = Guides.from_dict(raw(columns=[380, 20, 200]))
        self.assertEqual(list(g.columns), [20, 200, 380])

    def test_nearest(self):
        g = Guides.from_dict(raw())
        dist, line = g.nearest("col", 208)
        self.assertEqual(line, 200)
        self.assertEqual(dist, 8)

    def test_nearest_empty_axis(self):
        g = Guides.from_dict(raw(rows=[]))
        self.assertEqual(g.nearest("row", 10), (None, None))

    def test_derive_column_count(self):
        g = Guides.derive(1280, 800, cols=12, margin=40, gutter=24)
        self.assertEqual(len(g.columns), 13)
        self.assertEqual(g.columns[0], 40)
        self.assertLessEqual(g.columns[-1], 1241)

    def test_derive_rejects_impossible_grid(self):
        with self.assertRaises(GuideError):
            Guides.derive(400, 300, cols=20, margin=40, gutter=24)

    def test_roundtrip_dict(self):
        g = Guides.from_dict(raw())
        again = Guides.from_dict(g.as_dict())
        self.assertEqual(again.as_dict(), g.as_dict())


if __name__ == "__main__":
    unittest.main()
