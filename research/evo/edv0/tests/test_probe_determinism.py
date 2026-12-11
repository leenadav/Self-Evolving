"""Probe determinism check (study/probe_determinism.py): the pure comparison logic; the Go replays run only from the command line
(a skipped real case would fail the strict suite runner, so none is registered here)."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "study"))
import probe_determinism as PDT   # noqa: E402

A = {"i1": ("hit", {"p": [1, 2]}), "i2": ("no-hit", {})}


class T(unittest.TestCase):
    def test_identical(self):
        self.assertEqual(PDT.compare([A, dict(A), dict(A)]), {"inputs": 2, "differing": 0})

    def test_value_difference(self):
        b = dict(A); b["i1"] = ("hit", {"p": [1, 3]})
        self.assertEqual(PDT.compare([A, b]), {"inputs": 2, "differing": 1})

    def test_status_difference_and_missing(self):
        b = dict(A); b["i2"] = ("TIMEOUT", {}); del b["i1"]
        self.assertEqual(PDT.compare([A, b]), {"inputs": 2, "differing": 2})

    def test_summarise(self):
        s = PDT.summarise({"x": [A, A], "y": [A, dict(A, i2=("CRASH", {}))]})
        self.assertEqual((s["x"]["differing"], s["y"]["differing"], s["across_all"]["differing"]), (0, 1, 1))

    def test_empty(self):
        self.assertEqual(PDT.compare([]), {"inputs": 0, "differing": 0})


if __name__ == "__main__":
    unittest.main()
