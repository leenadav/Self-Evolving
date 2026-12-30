"""Self-tests of the core v2 look runner and judge (unified/replay/corev2_look.py, corev2_judge.py) that need no parser: arm parsing, the K
formula, and the judge's above/below/tie, false-accept and bar logic on synthetic look files, including refusing a smoke directory.
python3 -B tests/test_corev2_look.py"""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, os.path.join(ROOT, "unified", "replay")]

import corev2_judge as J  # noqa: E402
import corev2_look as L  # noqa: E402

DEV = J.DEV


def write(d, arm, scores, fa=None, smoke=False):
    os.makedirs(os.path.join(d, arm), exist_ok=True)
    for f in DEV:
        for b in range(3):
            x = {"fenced": 0, "fenced_share": 0.0}
            if not smoke:
                x.update(balanced=scores(f, b), false_accept=(fa(f, b) if fa else 0.1))
            with open(os.path.join(d, arm, "%s_%d.json" % (f, b)), "w") as fh:
                json.dump({"format": f, "build": b, "menus": {"ablated": x, "full": dict(x)}}, fh)


def judge(d, flag="F4"):
    out = io.StringIO()
    sys.argv = ["j", d, "A", "B", "--flag", flag]
    with redirect_stdout(out):
        J.main()
    return out.getvalue()


class Look(unittest.TestCase):
    def test_arms_and_k(self):
        self.assertEqual(L.parse_arm("A=v1"), ("A", ())); self.assertEqual(L.parse_arm("X=two_sided,split"), ("X", ("two_sided", "split")))
        with self.assertRaises(SystemExit):
            L.parse_arm("X=magic")
        self.assertEqual((L.k_for(5000), L.k_for(500000)), (225, 315))

    def test_bar_above_two_below_none(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "A", lambda f, b: .7)
            write(d, "B", lambda f, b: .8 if f in ("png", "bmp") else .7)
            out = judge(d)
            self.assertIn("above on 2 of 8, below on 0 of 8", out); self.assertIn("ADOPTED (bar)", out)

    def test_one_below_blocks_and_one_build_is_not_enough(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "A", lambda f, b: .7)
            write(d, "B", lambda f, b: .9 if f in ("png", "bmp") else (.6 if f == "wav" else (.85 if f == "gif" and b == 0 else .7)))
            out = judge(d)
            self.assertIn("above on 2 of 8, below on 1 of 8", out); self.assertIn("NOT ADOPTED", out)

    def test_false_accept_alternative_and_ceiling(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "A", lambda f, b: .7, lambda f, b: .2)
            write(d, "B", lambda f, b: .7, lambda f, b: .15 if f in ("png", "gif") else .2)
            self.assertIn("ADOPTED (alternative)", judge(d, "F4")); self.assertIn("NOT ADOPTED", judge(d, "F2"))
        with tempfile.TemporaryDirectory() as d:
            write(d, "A", lambda f, b: .7, lambda f, b: .2)
            write(d, "B", lambda f, b: .8 if f in ("png", "bmp") else .7, lambda f, b: .25 if f == "lz4" else .2)
            self.assertIn("NOT ADOPTED", judge(d))

    def test_smoke_directory_is_not_a_look(self):
        with tempfile.TemporaryDirectory() as d:
            write(d, "A", None, smoke=True); write(d, "B", None, smoke=True)
            with self.assertRaises(SystemExit):
                judge(d)

    def test_proxy_redrawn_away_from_seeds_and_test(self):
        import random
        seeds = [b"aa", b"bb"]; test = {L.key(b"ac")}
        def mutate(s, seeds, r):   # often returns the seed itself, a test item or the other seed
            return r.choice([s, b"ac", b"bb", s + bytes([r.randrange(256)])])
        P, redrawn = L.proxy_draw(seeds, test, mutate, random.Random(1), per=20)
        keys = [L.key(x) for x in P]
        self.assertEqual(len(P), 40); self.assertEqual(len(set(keys)), 40); self.assertGreater(redrawn, 0)
        self.assertFalse(set(keys) & ({L.key(s) for s in seeds} | test))

    def test_fenced_in_confirm_counts_distinct_fenced_draws(self):
        fence = frozenset({L.key(b"x"), L.key(b"y")})
        self.assertEqual(L.fenced_in_confirm([b"x", b"x", b"z", b"y"], fence), 2)
        self.assertEqual(L.fenced_in_confirm([b"z"], fence), 0)


if __name__ == "__main__":
    res = unittest.main(exit=False, verbosity=1).result
    print("OK" if res.wasSuccessful() else "FAIL")
