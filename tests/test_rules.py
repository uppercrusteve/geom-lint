import os
import unittest

from geomlint.extract import ExtractError, extract
from geomlint.guides import Guides
from geomlint.report import grade, score
from geomlint.rules import run

HERE = os.path.dirname(__file__)
FIX = os.path.join(HERE, "..", "fixtures")


def load(name, guides="guides.json"):
    with open(os.path.join(FIX, name), encoding="utf-8") as fh:
        html = fh.read()
    return extract(html), Guides.load(os.path.join(FIX, guides))


def rules_of(issues):
    return {i.rule for i in issues}


class RuleTest(unittest.TestCase):
    def test_good_page_has_no_issues(self):
        boxes, guides = load("good.html")
        self.assertEqual(run(boxes, guides), [])

    def test_good_page_scores_full(self):
        boxes, guides = load("good.html")
        self.assertEqual(score(run(boxes, guides)), 100)
        self.assertEqual(grade(100), "A")

    def test_off_column(self):
        boxes, guides = load("off.html")
        hits = [i for i in run(boxes, guides) if i.rule == "G101"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].target, "kicker")
        self.assertAlmostEqual(hits[0].delta, 10)

    def test_baseline_drift(self):
        boxes, guides = load("off.html")
        hits = [i for i in run(boxes, guides) if i.rule == "G103"]
        self.assertEqual(len(hits), 1)
        self.assertAlmostEqual(hits[0].delta, 60)

    def test_gutter_bleed_and_exemption(self):
        boxes, guides = load("bleed.html")
        hits = [i for i in run(boxes, guides) if i.rule == "G105"]
        self.assertEqual([i.target for i in hits], ["wide"])
        self.assertEqual(hits[0].severity, "warn")

    def test_overlap_skipped_by_group(self):
        boxes, guides = load("overlap.html")
        hits = [i for i in run(boxes, guides) if i.rule == "G106"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].target, "one×two")

    def test_escape(self):
        boxes, guides = load("escape.html")
        hits = [i for i in run(boxes, guides) if i.rule == "G107"]
        self.assertEqual(len(hits), 1)
        self.assertAlmostEqual(hits[0].delta, 80)

    def test_rhythm_offunit(self):
        boxes, guides = load("rhythm.html")
        hits = [i for i in run(boxes, guides) if i.rule == "G104"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].target, "s2")

    def test_rhythm_silent_on_unit_multiples(self):
        boxes, guides = load("rhythm.html")
        boxes[1].y = 228
        boxes[2].y = 256
        hits = [i for i in run(boxes, guides) if i.rule == "G104"]
        self.assertEqual(hits, [])

    def test_svg_rect_geometry(self):
        boxes = extract('<svg><rect x="200" y="200" width="152" height="48"/></svg>')
        self.assertEqual((boxes[0].x, boxes[0].w), (200, 152))

    def test_bad_data_box(self):
        with self.assertRaises(ExtractError):
            extract('<div data-box="1,2,3"></div>')

    def test_negative_size(self):
        with self.assertRaises(ExtractError):
            extract('<div data-box="1,2,-3,4"></div>')

    def test_unknown_rule(self):
        boxes, guides = load("good.html")
        with self.assertRaises(KeyError):
            run(boxes, guides, ("nope",))

    def test_script_style_ignored(self):
        boxes = extract('<style>x</style><script>y</script><div data-box="1,2,3,4"/>')
        self.assertEqual(len(boxes), 1)


if __name__ == "__main__":
    unittest.main()
