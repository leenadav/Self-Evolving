"""FILETYPE-3 on invented data only."""
import argparse
import collections
import importlib.util
import json
import os
import sys
import tempfile
import types
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE]
import strings as S  # noqa: E402


def load(name):
    spec = importlib.util.spec_from_file_location("code3_" + name, os.path.join(HERE, "code3", name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def data():
    """Positives hold alpha (or, newly, gamma); one kind of negative also holds alpha, together with beta."""
    X, st, y = [], [], []
    for i in range(120):
        k = i % 4
        X.append(bytes((i * 37 + j * 11) % 251 for j in range(30)) + (b"alpha", b"gamma", b"alpha beta", b"other")[k])
        st.append("s%d" % (i % 40))
        y.append(k < 2)
    pos = sum(1 << i for i, p in enumerate(y) if p)
    return X, st, y, pos, ((1 << 120) - 1) & ~pos


class T(unittest.TestCase):
    def test_repair_keeps_narrows_and_adds(self):
        R = load("repair")
        X, st, y, pos, neg = data()
        old = [((True, b"alpha"),)]
        new = R.repair(old, X, st, pos, neg, S.candidates(X, pos, neg))
        self.assertEqual(new[0][0], (True, b"alpha"))               # the old knowledge is still the core of the first alternative
        self.assertGreater(len(new[0]), 1)                          # narrowed
        self.assertEqual([S.holds(new, x) for x in X], y)           # and the new kind of positive was added

    def test_correct_is_repaired_plus_fresh(self):
        R = load("repair")
        X, st, y, pos, neg = data()
        out = R.correct([[((True, b"alpha"),)]] * 5, X, st, pos, neg)
        self.assertEqual(out[5:], S.learn_vote(X, st, pos, neg))
        self.assertEqual([S.vote(out, x) for x in X], y)

    def test_hopeless_alternative_is_dropped(self):
        R = load("repair")
        X = [b"same bytes"] * 40
        pos = (1 << 20) - 1
        self.assertEqual(R.repair([((True, b"same"),)], X, ["s%d" % i for i in range(40)], pos, ((1 << 40) - 1) & ~pos, []), [])

    def test_outcome(self):
        R = load("run")
        said = {f: "ADDED" for f in R.NAME}
        rec = {f: (180, 175, 200) for f in R.NAME}
        ok = lambda **k: R.outcome(**dict(dict(said=said, wrong=(30, 20), base=1000, ci=[0.001, 0.02], recall=rec, broken="", unknown=[(9, 5, 100), (9, 5, 100)], afresh=[0.001, 0.01], tail=""), **k))  # noqa: E731
        self.assertTrue(ok().startswith("CORRECTED"))
        self.assertIn("limit 5%: met", ok())
        self.assertIn("limit 5%: not met", ok(unknown=[(9, 6, 100)] * 2))
        self.assertIn("undecidable", ok(unknown=[(9, 1, 99)] * 2))
        self.assertNotIn("no better than re-learning", ok())
        self.assertIn("no better than re-learning", ok(afresh=[0.0, 0.01]))
        for k in ({"wrong": (30, 21)}, {"ci": [0.0, 0.02]}, {"recall": dict(rec, py=(180, 173, 200))}, {"said": dict(said, go="misses recall")}, {"broken": "TestDetect"}):
            self.assertTrue(ok(**k).startswith("NOT CORRECTED"), k)

    def test_held_out_formats(self):
        D = load("draw")
        s = D.sources
        self.assertFalse(s.HELD_OUT & (s.base.KNOWN | s.RARE | {"pm", "t", "mjs"}))
        self.assertEqual({"ex", "exs", "eex", "heex"} & s.HELD_OUT, {"ex", "exs", "eex", "heex"})
        self.assertFalse(s.RELATED - s.HELD_OUT)
        self.assertTrue(D.near(set(range(10)), set(range(3, 13))))
        self.assertFalse(D.near(set(range(10)), set(range(4, 14))))

    def test_held_out_copies_are_dropped(self):
        D = load("draw")
        with tempfile.TemporaryDirectory() as t:
            a = argparse.Namespace(train=t + "/tr", out=t + "/te")
            body = {"o": b"apply plugin: java\nversion one", "n": b"apply plugin: java\nversion two", "k": b"something else entirely, 12345"}
            for d, ids in (("/tr", ""), ("/tr/heldout_dev", "o"), ("/te", "nk")):
                os.makedirs(t + d + "/files")
                json.dump([{"id": i, "y": "gradle", "unseen": True} for i in ids], open(t + d + "/rows.json", "w"))
                for i in ids:
                    with open(t + d + "/files/%s.bin" % i, "wb") as f:
                        f.write(body[i])
            lost = collections.Counter()

            def nearest(X, Z):                                      # rivals.nearest in plain Python: the test machine has no numpy
                G = [S.grams(x) for x in X]
                return [max((len(S.grams(z) & g) / len(S.grams(z) | g), i) for i, g in enumerate(G)) for z in Z]
            with mock.patch.dict(sys.modules, rivals=types.SimpleNamespace(nearest=nearest)):
                self.assertEqual([r["id"] for r in D.drop_near(a, json.load(open(t + "/te/rows.json")), lost)], ["k"])
            self.assertEqual(sum(lost.values()), 1)


if __name__ == "__main__":
    unittest.main()
