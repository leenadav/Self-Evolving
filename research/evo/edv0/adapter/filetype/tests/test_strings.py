"""Invented data only."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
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
        X, _, Y, _, _ = data()
        for m, f in simple.ALL.items():
            h = f(X, Y, range(60), "p", ("n",))
            self.assertIsInstance(h(X[0]), bool, m)


if __name__ == "__main__":
    unittest.main()
