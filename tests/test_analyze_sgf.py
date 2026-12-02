#!/usr/bin/env python3
"""Tests for scripts/analyze_sgf.py and scripts/sgf_parser.py.

These run without a real KataGo: tests/fake_katago.py stands in for
the analysis engine. Run from the repo root:

    python3 -m unittest discover -s tests -v
"""

import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)

from sgf_parser import parse_sgf, sgf_to_board  # noqa: E402

FAKE = os.path.join(ROOT, "tests", "fake_katago.py")
SAMPLE = os.path.join(ROOT, "examples", "sample_game.sgf")
ANALYZER = os.path.join(SCRIPTS, "analyze_sgf.py")

DROPS_HEADING = {
    "en": "Biggest winrate drops",
    "zh": "胜率下降最大的几手",
    "ja": "勝率が大きく下がった手",
}


class TestSgfParser(unittest.TestCase):
    def test_coordinate_conversion(self):
        self.assertEqual(sgf_to_board("pd", 19, 19), "Q16")
        self.assertEqual(sgf_to_board("aa", 19, 19), "A19")
        self.assertEqual(sgf_to_board("ss", 19, 19), "T1")
        # Column "i" is the 9th SGF column; board letters skip "I".
        self.assertEqual(sgf_to_board("ia", 19, 19), "J19")

    def test_pass(self):
        self.assertEqual(sgf_to_board("", 19, 19), "pass")
        self.assertEqual(sgf_to_board("tt", 19, 19), "pass")
        game = parse_sgf("(;SZ[19];B[pd];W[];B[tt])")
        self.assertEqual(game.moves,
                         [("B", "Q16"), ("W", "pass"), ("B", "pass")])

    def test_sample_game(self):
        with open(SAMPLE, encoding="utf-8") as f:
            game = parse_sgf(f.read())
        self.assertEqual(game.size_x, 19)
        self.assertEqual(game.size_y, 19)
        self.assertEqual(game.komi, 7.5)
        self.assertEqual(game.black_name, "Black Player")
        self.assertEqual(game.white_name, "White Player")
        self.assertEqual(len(game.moves), 30)
        self.assertEqual(game.moves[0], ("B", "Q16"))
        self.assertEqual(game.moves[1][0], "W")
        colors = [c for c, _ in game.moves]
        self.assertEqual(colors, ["B", "W"] * 15)


class TestEndToEnd(unittest.TestCase):
    def run_analyzer(self, lang, extra_out=True):
        tmp = tempfile.mkdtemp()
        model = os.path.join(tmp, "model.bin.gz")
        config = os.path.join(tmp, "analysis.cfg")
        for path in (model, config):
            with open(path, "w") as f:
                f.write("dummy\n")
        out = os.path.join(tmp, "report.txt")
        cmd = [sys.executable, ANALYZER, SAMPLE,
               "--katago", FAKE, "--model", model, "--config", config,
               "--lang", lang]
        if extra_out:
            cmd += ["--out", out]
        result = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = result.stdout
        if extra_out:
            with open(out, encoding="utf-8") as f:
                self.assertEqual(f.read(), report)
        return report

    def test_report_en(self):
        report = self.run_analyzer("en")
        self.assertIn(DROPS_HEADING["en"], report)
        self.assertIn("Winrate", report)
        self.assertIn("Black Player", report)
        # A per-move line: move 1, Black, Q16.
        self.assertIn("Q16", report)

    def test_report_zh(self):
        report = self.run_analyzer("zh")
        self.assertIn(DROPS_HEADING["zh"], report)
        self.assertIn("黑棋", report)

    def test_report_ja(self):
        report = self.run_analyzer("ja")
        self.assertIn(DROPS_HEADING["ja"], report)
        self.assertIn("対局者", report)

    def test_missing_engine_clean_error(self):
        result = subprocess.run(
            [sys.executable, ANALYZER, SAMPLE,
             "--katago", "/nonexistent/katago",
             "--model", "/nonexistent/model.bin.gz",
             "--config", "/nonexistent/analysis.cfg"],
            capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Error", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
