import contextlib
import io
import json
import os
import tempfile
import unittest

from geomlint.cli import main

HERE = os.path.dirname(__file__)
FIX = os.path.join(HERE, "..", "fixtures")


def call(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class CliTest(unittest.TestCase):
    def test_clean_exit_zero(self):
        code, out, _ = call(
            [os.path.join(FIX, "good.html"), "-g", os.path.join(FIX, "guides.json")]
        )
        self.assertEqual(code, 0)
        self.assertIn("得分 100 (A)", out)

    def test_errors_exit_one(self):
        code, out, _ = call(
            [os.path.join(FIX, "off.html"), "-g", os.path.join(FIX, "guides.json")]
        )
        self.assertEqual(code, 1)
        self.assertIn("G101", out)

    def test_fail_on_never(self):
        code, _, _ = call(
            [
                os.path.join(FIX, "off.html"),
                "-g",
                os.path.join(FIX, "guides.json"),
                "--fail-on",
                "never",
            ]
        )
        self.assertEqual(code, 0)

    def test_fail_on_warn(self):
        code, _, _ = call(
            [
                os.path.join(FIX, "bleed.html"),
                "-g",
                os.path.join(FIX, "guides.json"),
                "--fail-on",
                "warn",
            ]
        )
        self.assertEqual(code, 1)

    def test_json_payload(self):
        code, out, _ = call(
            [
                os.path.join(FIX, "escape.html"),
                "-g",
                os.path.join(FIX, "guides.json"),
                "--json",
                "--fail-on",
                "never",
            ]
        )
        data = json.loads(out)
        self.assertEqual(data["stats"]["errors"], 1)
        self.assertEqual(data["issues"][0]["rule"], "G107")

    def test_only_selected_rules(self):
        code, out, _ = call(
            [
                os.path.join(FIX, "off.html"),
                "-g",
                os.path.join(FIX, "guides.json"),
                "--rules",
                "escape",
                "--fail-on",
                "never",
            ]
        )
        self.assertEqual(code, 0)
        self.assertNotIn("G101", out)

    def test_missing_guides_file(self):
        code, _, err = call(
            [os.path.join(FIX, "good.html"), "-g", os.path.join(FIX, "nope.json")]
        )
        self.assertEqual(code, 2)
        self.assertIn("guides", err)

    def test_print_guides(self):
        code, out, _ = call(["--print-guides", "--width", "1000", "--height", "600"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["canvas"]["w"], 1000)

    def test_no_html(self):
        code, _, err = call([])
        self.assertEqual(code, 2)
        self.assertIn("print-guides", err)

    def test_guides_used_as_html(self):
        code, _, err = call(
            [os.path.join(FIX, "guides.json"), "-g", os.path.join(FIX, "guides.json")]
        )
        self.assertEqual(code, 0)
        self.assertIn("0 个盒子", err + "0 个盒子")

    def test_bad_guides_json(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            fh.write('{"canvas": {"w": 10}}')
            path = fh.name
        try:
            code, _, err = call([os.path.join(FIX, "good.html"), "-g", path])
            self.assertEqual(code, 2)
            self.assertIn("canvas", err)
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
