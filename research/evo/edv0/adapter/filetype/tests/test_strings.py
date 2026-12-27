"""Invented data only."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import draw  # noqa: E402
import emit_go  # noqa: E402
import simple  # noqa: E402
import strings as S  # noqa: E402


def data():
    X, sites, Y = [], [], []
    for i in range(60):
        k = i % 3
        body = bytes((i * 37 + j * 11) % 251 for j in range(40))
        X.append({0: b"HDR" + body + b"alpha", 1: b"HDR" + body + b"beta!", 2: b"HDR" + body + b"other"}[k])
        Y.append("p" if k < 2 else "n")
        sites.append("s%d" % (i % 20))
    pos = sum(1 << i for i, y in enumerate(Y) if y == "p")
    return X, sites, Y, pos, ((1 << 60) - 1) & ~pos


class T(unittest.TestCase):
    def test_alternatives_or_negation(self):
        X, st, _, pos, neg = data()
        rules = S.learn_vote(X, st, pos, neg)
        self.assertEqual([S.vote(rules, x) for x in X], [bool(pos >> i & 1) for i in range(60)])

    def test_too_few_sites_abstains(self):
        X, _, _, pos, neg = data()
        self.assertEqual(S.learn(X, ["one"] * 60, pos, neg), [])

    def test_empty_never_matches(self):
        self.assertFalse(S.vote([[], [], []], b"x"))
        self.assertFalse(S.vote([[], [((1, b"x"),)]], b"x"))   # a tie is not a majority

    def test_go_source(self):
        g = emit_go.go_func("LearnedPpt", [[((1, b"a\x00"), (0, b"\""))], []])
        self.assertIn('(has("\\x61\\x00") && !has("\\x22"))', g)
        self.assertIn("if false {", g)

    def test_simple_methods(self):
        X, st, Y, _, _ = data()
        for m, f in simple.ALL.items():
            h = f(X, Y, st, range(60), "p", ("n",))
            self.assertIsInstance(h(X[0]), bool, m)

    def test_nearest_grams(self):
        f = simple.nearest_grams([b"abcdefghij", b"zyxwvutsrq", b"abcdefghij"])
        self.assertEqual(f(b"abcdefghij"), (1.0, 0))
        j, i = f(b"--zyxwvutsrq")
        self.assertEqual(i, 1)
        self.assertAlmostEqual(j, 17 / 23)
        self.assertEqual(f(b"0123456789"), (0.0, 0))

    def test_draw_order(self):
        by = {e: [] for e in draw.WANT}
        for e in ("ppt", "gif"):
            by[e] = [("%03d" % i, i, None, "used" if i < 3 else "other" if i < 6 else "new%d" % (i // 4)) for i in range(18)]
        got = draw.choose(by, {"ppt": {"used"}, "gif": {"used"}, "doc": {"other"}})
        p = [r for r in got if r["ext"] == "ppt"]
        self.assertEqual([r["strict"] for r in p], sorted((r["strict"] for r in p), reverse=True))
        self.assertEqual(sum(not r["strict"] for r in p), 3)
        self.assertNotIn("used", {r["site"] for r in p})
        self.assertEqual([r["site"] for r in got if r["ext"] == "gif" and r["same_site"]], ["used"] * 3)

    def test_verdicts(self):
        import run
        ok = {"tp": 95, "n": 100, "sib": 80, "solved": True, "clean": True}
        shuf = [{"tp": 0, "n": 100}] * 5
        self.assertEqual(run.verdict("ppt", ok, shuf, 30, True, 0.1, [0.02, 0.2]), "WIN")
        self.assertEqual(run.verdict("ppt", ok, shuf, 19, True, 0.1, [0.02, 0.2]), "undecidable")
        self.assertEqual(run.verdict("ppt", dict(ok, sib=59), shuf, 30, True, 0.1, [0.02, 0.2]), "undecidable")
        self.assertEqual(run.verdict("ppt", ok, shuf[:4] + [{"tp": 11, "n": 100}], 30, True, 0.1, [0.02, 0.2]), "fails the shuffle bar")
        self.assertEqual(run.verdict("ppt", ok, shuf, 30, False, 0.9, [0.8, 1.0]), "no valid rival")
        self.assertEqual(run.verdict("ppt", dict(ok, solved=False), shuf, 30, True, 0.1, [0.02, 0.2]), "better recall, but misses line 1")
        self.assertEqual(run.verdict("ppt", ok, shuf, 30, True, 0.04, [0.02, 0.2]), "not better than simple methods")
        self.assertTrue(run.outcome({"doc": "ok", "ppt": "WIN", "xml": "WIN"}).startswith("BOTH"))
        self.assertTrue(run.outcome({"doc": "ok", "ppt": "WIN", "xml": "undecidable"}).startswith("ONE"))
        self.assertTrue(run.outcome({"doc": "pipeline defect", "ppt": "WIN", "xml": "WIN"}).startswith("INVALID"))


if __name__ == "__main__":
    unittest.main()
