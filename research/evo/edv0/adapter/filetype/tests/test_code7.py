"""FILETYPE-7 on invented data only (no numpy, no clustering)."""
import importlib.util
import os
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, "code7", path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


D, R = load("code7_discover", "discover.py"), load("code7_run", "run.py")


class T(unittest.TestCase):
    def test_own_test(self):
        self.assertEqual(D.agreement([5] * 6 + [1] * 2 + [0] * 9), (8, .75))
        self.assertEqual(D.agreement([0, 0]), (0, 0.0))
        self.assertTrue(D.real([5] * 14 + [2] * 6))
        self.assertFalse(D.real([5] * 13 + [2] * 7))
        self.assertFalse(D.real([5] * 19))

    def test_choose(self):
        a = [5] * 30 + [0] * 70
        inside_a = [5] * 25 + [3] * 5 + [0] * 70                           # the same files, agrees less
        b = [0] * 60 + [5] * 27 + [1] * 3 + [0] * 10
        mixed = [1] * 40 + [5] * 10 + [0] * 50
        self.assertEqual(D.choose({0: inside_a, 1: b, 2: a, 3: mixed}), [2, 1])

    def test_cohesive(self):
        class G:
            def __init__(self, of, m):
                self.of, self.m = of, m

            def cohesion(self):
                return self.m
        of = [0] * 10 + [1] * 10
        g = {2: G(of, {0: .9, 1: .5}), 3: G([0] * 9 + [2] + [1] * 10, {0: .8, 1: .7})}
        self.assertEqual(D.cohesive(g, 9), [(2, 0), (3, 1)])               # (3, 0) and (2, 1) are mostly in groups taken already
        self.assertEqual(D.cohesive(g, 1), [(2, 0)])

    def test_name(self):
        self.assertEqual(D.name(["rs"] * 5), "rs")
        self.assertIsNone(D.name(["rs"] * 4 + ["md"]))
        self.assertIsNone(D.name(["txt"] * 5))

    def test_typical_and_examples(self):
        of = [0] * 50 + [1] * 50
        near = [[.9 - i / 1000, .1] for i in range(50)] + [[.2, .9] for _ in range(50)]
        self.assertEqual(D.typical(near, of, 0, ["a", "a"] + list("bcdefgh") * 10), [0, 2, 3, 4, 5])
        pos, neg, known = D.examples(near, of, 0, 7)
        self.assertEqual(pos, list(range(45)))                             # the loosest tenth is left out
        self.assertEqual((neg, known), (list(range(50, 100)), list(range(7))))

    def test_score(self):
        sc = R.score(["rs"] * 60 + ["go"] * 2 + [None] * 40, ["rs"] * 57 + ["md"] * 5 + ["rs"] * 40)
        self.assertEqual(sc, {"rs": (57, 60, 97), "go": (0, 2, 0)})
        self.assertEqual(R.good(sc), ["rs"])
        self.assertEqual(R.good({"rs": (53, 60, 97)}), [])                 # right too seldom
        self.assertEqual(R.good({"rs": (57, 60, 120)}), [])                # finds too few
        self.assertEqual(R.good({"rs": (40, 40, 40)}), [])                 # too few files to say

    def test_install(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(d + "/internal/magic")
            with open(d + "/tree.go", "w") as h:
                h.write('package m\nvar (\n\ttext      = newMIME("text/plain", ".txt", magic.Text, a, b)\n)\n')
            with mock.patch.object(R.emit_go, "go_func", lambda n, v: "func %s" % n):
                R.install(d, {f: [] for f in R.NAME}, [("7", "rs", [])])
            t = open(d + "/tree.go").read()
            self.assertIn("magic.Text, a, b, learnedKpy, learnedKrb, learnedKgo, learnedKtoml, learnedN7)", t)
            self.assertIn('learnedN7 = newMIME("text/x-found-rs", ".rs", magic.LearnedN7)', t)

    def test_outcome(self):
        ok = lambda **k: R.outcome(dict(dict(kinds=["a", "b", "c"], pooled=(90, 100), rival=[0, 1, 2, 2, 3], old=0, broken="", floor=""), **k), "")  # noqa: E731
        self.assertTrue(ok().startswith("FINDS NEW KINDS BY ITSELF: a, b, c"))
        for k in ({"kinds": ["a", "b"], "rival": [0] * 5}, {"pooled": (89, 100)}, {"pooled": (0, 0)}, {"rival": [3, 3, 0, 0, 0]}, {"old": 1}, {"broken": "TestX"}):
            self.assertTrue(ok(**k).startswith("DOES NOT FIND"), k)
        self.assertTrue(ok(floor="few").startswith("UNDECIDABLE"))


if __name__ == "__main__":
    unittest.main()
