"""FILETYPE-3 on invented data only."""
import importlib.util
import os
import sys
import unittest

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
        ok = lambda **k: R.outcome(**dict(dict(said=said, wrong=(30, 20), base=1000, ci=[0.001, 0.02], recall=rec, broken="", unknown=(9, 5, 100), tail=""), **k))  # noqa: E731
        self.assertTrue(ok().startswith("CORRECTED"))
        self.assertIn("limit 5%: met", ok())
        self.assertIn("limit 5%: not met", ok(unknown=(9, 6, 100)))
        self.assertIn("undecidable", ok(unknown=(9, 1, 99)))
        for k in ({"wrong": (30, 21)}, {"ci": [0.0, 0.02]}, {"recall": dict(rec, py=(180, 173, 200))}, {"said": dict(said, go="misses recall")}, {"broken": "TestDetect"}):
            self.assertTrue(ok(**k).startswith("NOT CORRECTED"), k)

    def test_held_out_formats(self):
        D = load("draw")
        s = D.sources
        self.assertFalse(s.HELD_OUT & (s.base.KNOWN | s.RARE | {"pm", "t", "mjs"}))
        self.assertEqual({"ex", "exs", "eex", "heex"} & s.HELD_OUT, {"ex", "exs", "eex", "heex"})
        self.assertTrue(D.near(set(range(10)), set(range(3, 13))))
        self.assertFalse(D.near(set(range(10)), set(range(4, 14))))


if __name__ == "__main__":
    unittest.main()
