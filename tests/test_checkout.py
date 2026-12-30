"""Regression cases for checkout."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import pathportico as tool

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name="checkout"):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def check(**changes):
    return tool.analyze({**load(), **changes}, EXAMPLES)


class CheckoutTest(unittest.TestCase):
    def test_example_and_cli(self):
        payload = load()
        expected = load("checkout.report")
        self.assertEqual(tool.analyze(payload, EXAMPLES), expected)
        self.assertEqual(payload, load())
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(tool.main([str(EXAMPLES / "checkout.json"), "--json"]), 1)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_unrepresentable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for invalid in ("1e999", "[" * 10000 + "0" + "]" * 10000):
                path.write_text(
                    json.dumps(load())[:-1] + ', "extra":' + invalid + "}", encoding="utf8"
                )
                stderr, stdout = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(tool.main([str(path), "--json"]), 2)
                self.assertFalse(stdout.getvalue())
                self.assertIn("input error:", stderr.getvalue())

    def test_utf16_boundary(self):
        result = check()
        self.assertEqual(result["summary"]["root_utf16_units"], 11)
        (violation,) = result["details"]["violations"]
        self.assertEqual(
            (violation["path"], violation["utf16_units"], violation["over_by"]),
            ("lib/site.py", 22, 1),
        )
        self.assertEqual(check(checkout_root="D:\\release\\"), result)
        self.assertTrue(check(max_utf16_path=22)["ok"])

    def test_git_inventory_keeps_whitespace(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = ["prefix/line\nbreak", "a b/x", "name ", "CON .txt"]
            (root / "index").write_bytes(("\0".join(files) + "\0").encode())
            result = tool.analyze({"paths_file": "index"}, root)
            self.assertEqual(result, tool.analyze({"paths": files}, root))
            self.assertEqual(
                [v["path"] for v in result["details"]["violations"]], [files[0], files[2], files[3]]
            )

    def test_truncation_ambiguity_and_invalid_utf8(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for raw in (b"", b"one\0two", b"\0", b"a\0\0", b"\xff\0"):
                (root / "index").write_bytes(raw)
                with self.subTest(raw=raw), self.assertRaises(ValueError):
                    tool.analyze({"paths_file": "index"}, root)
        with self.assertRaises(ValueError):
            check(paths_file="index")

    def test_unsafe_inputs(self):
        for value in (True, "", None, "../x", "C:/x", "/tmp/file"):
            with self.assertRaises(ValueError):
                tool.analyze({"paths_file": value}, EXAMPLES)
        for value in (False, "", " \t", "\0"):
            with self.assertRaises(ValueError):
                check(checkout_root=value)
