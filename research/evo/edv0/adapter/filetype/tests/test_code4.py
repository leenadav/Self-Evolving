"""FILETYPE-4 on invented data only."""
import collections
import importlib.util
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE]
import strings as S  # noqa: E402


def load(name):
    spec = importlib.util.spec_from_file_location("code4_" + name, os.path.join(HERE, "code4", name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


A, G = [((True, b"alpha"),)], [((True, b"gamma"),)]


class T(unittest.TestCase):
    def test_doubt(self):
        L = load("loop")
        r = {"a": [A, A, A, G, G], "b": [G] * 5}
        self.assertEqual(L.doubt(r, b"none"), 2.5)
        self.assertEqual(L.doubt(r, b"alpha"), .5)
        self.assertEqual(L.doubt(r, b"alpha gamma"), 2.0)           # both formats claimed
        self.assertEqual(L.most_doubted(r, [b"none", b"alpha", b"alpha gamma"], ["x", "y", "z"], [0, 1, 2], 2), [1, 2])

    def test_hunt_reads_only_the_labels_it_asks_for_and_corrects(self):
        L = load("loop")
        rng = random.Random(1)

        def noise():
            return bytes(rng.randrange(1, 32) for _ in range(20))
        base = [(noise() + (b"alpha" if i % 2 else b"other"), "o%d" % (i % 20), "a" if i % 2 else "z") for i in range(80)]
        X = [noise() + (b"alpha", b"alpha beta", b"other")[i % 3] for i in range(90)]         # new to the rules: "alpha beta" is not an a
        old = {"a": [A, A, A, [((True, b"alpha"), (False, b"beta"))], [((True, b"alpha"), (False, b"beta"))]]}
        asked = []

        def ask(i):
            asked.append(i)
            return "a" if i % 3 == 0 else "z"
        rules, picked = L.hunt(old, base, X, [str(i) for i in range(90)], ["p%d" % (i % 30) for i in range(90)], ask, 2, 15)
        self.assertEqual(asked, picked)
        self.assertEqual(len(set(picked)), 30)
        self.assertEqual({i % 3 for i in picked[:15]}, {1})                                  # it doubts exactly the kind it gets wrong
        self.assertEqual([S.vote(rules["a"], x) for x in X], [i % 3 == 0 for i in range(90)])

    def test_matched_keeps_the_answers(self):
        R = load("run")
        said = ["py", None, "go", None, "py", None, "py"]
        got = R.matched(random.Random(0), [0, 1, 3], said)
        self.assertEqual(collections.Counter(said[i] for i in got), {"py": 1, None: 2})

    def test_outcome(self):
        R = load("run")
        ok = lambda **k: R.outcome(**dict(dict(found=(50, 80, 10.0, 16.0), fixed=[.001, .01], rand=[.001, .01], beaten=4, wrong=20, base=1000, recall={f: (180, 175, 200) for f in R.NAME}, broken="", floor="", tail=""), **k))  # noqa: E731
        self.assertTrue(ok().startswith("MARKS A PART OF ITS MISTAKES; CORRECTING ON THEM HELPS"))
        self.assertTrue(ok(found=(49, 80, 10.0, 16.0)).startswith("DOES NOT MARK"))
        self.assertTrue(ok(found=(50, 80, 10.0, 17.0)).startswith("DOES NOT MARK"))
        for k in ({"fixed": [0, .01]}, {"rand": [0, .01]}, {"beaten": 3}, {"wrong": 21}, {"recall": {"py": (180, 173, 200)}}, {"broken": "TestX"}):
            self.assertTrue(ok(**k).startswith("MARKS A PART OF ITS MISTAKES; CORRECTING ON THEM DOES NOT"), k)
        self.assertTrue(ok(floor="few").startswith("UNDECIDABLE"))

    def test_expected_with_the_same_answers(self):
        R = load("run")
        self.assertEqual(R.expected([0, 1, 4], ["py", "py", None, None, None, None], {0, 2}), 1.25)     # 2 x 1/2 + 1 x 1/4

    def test_linked_packages_are_one_group(self):
        D = load("draw")
        few = [("a", {"k1"}), ("b", {"k2"}), ("c", {"k1", "k3"}), ("d", {"k3"}), ("b", {"k4"}), ("e", {"k4"})]
        g, split = D.groups(few + [("z%d" % i, {"y%d" % i}) for i in range(94)])
        self.assertEqual(split, [])
        g = {k: v for k, v in g.items() if k[0] != "z"}
        self.assertEqual(g, {"a": "a", "c": "a", "d": "a", "b": "b", "e": "b"})

    def test_a_giant_group_falls_back_to_owners(self):
        D = load("draw")
        g, split = D.groups([("s%d" % (i // 2), {"n%d" % i, "unknown"}) for i in range(20)] + [("u%d" % i, {"m%d" % i}) for i in range(3)])
        self.assertEqual(split, [20])
        self.assertEqual(len(set(g.values())), 13)

    def test_a_group_is_in_one_half(self):
        D = load("draw")
        self.assertEqual({D.half("owner:x") for _ in range(3)}, {D.half("owner:x")})
        n = collections.Counter(D.half("owner:%d" % i) for i in range(1000))
        self.assertTrue(400 < n["pool"] < 600)


if __name__ == "__main__":
    unittest.main()
