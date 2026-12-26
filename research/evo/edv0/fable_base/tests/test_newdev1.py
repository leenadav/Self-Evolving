"""NEWDEV-1 adapter: unit tests (no learner run; the end-to-end smoke on synthetic rows is envcheck_newdev1_toy.py)."""
import json
import os
import random
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import newdev1 as N  # noqa: E402


def naive(a, b):
    d = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        d[i][0] = i
    for j in range(len(b) + 1):
        d[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
    return d[-1][-1]


def dec(label, group, learner, memorise=False, shuffled=(), step="det", edits=None):
    r = {"label": label, "group": group, "step": step, "edits": edits}
    return r, {"learner": learner, "memorise": memorise, "widen": learner, "shuffled": list(shuffled)}


class Lev(unittest.TestCase):
    def test_lev_matches_naive_and_cap(self):
        rng = random.Random(1)
        for _ in range(300):
            a = bytes(rng.randrange(4) for _ in range(rng.randrange(0, 9)))
            b = bytes(rng.randrange(4) for _ in range(rng.randrange(0, 9)))
            d = naive(a, b)
            self.assertEqual(N.lev(a, b), d)
            for cap in (0, 1, 2, 3):
                self.assertEqual(N.lev(a, b, cap), d if d <= cap else cap + 1)

    def test_nearest_ties(self):
        refs = [(0, b"abcd"), (1, b"abce"), (2, b"zzzzzzzz"), (3, b"abcf")]
        d, at = N.nearest(b"abcx", refs)
        self.assertEqual(d, 1)
        self.assertEqual(sorted(at), [0, 1, 3])


class Stats(unittest.TestCase):
    def test_clopper_pearson(self):
        self.assertEqual(N.clopper_pearson(0, 10)[0], 0.0)
        self.assertAlmostEqual(N.clopper_pearson(0, 10)[1], 0.3085, places=3)
        lo, hi = N.clopper_pearson(5, 10)
        self.assertAlmostEqual(lo, 0.1871, places=3)
        self.assertAlmostEqual(hi, 0.8129, places=3)
        self.assertIsNone(N.clopper_pearson(0, 0))


class Input(unittest.TestCase):
    def _write(self, rows):
        p = os.path.join(tempfile.mkdtemp(), "rows.jsonl")
        with open(p, "w") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        return p

    def test_load_rows_refusals(self):
        ok = {"family": "C1", "id": "x", "group": "g", "fold": "A", "label": "pos", "transport": "udp", "hex": "00"}
        self.assertEqual(len(N.load_rows(self._write([ok]))), 1)
        for bad in ({"family": "C2"}, {"fold": "C"}, {"label": "neg"}, {"transport": "sctp"}):
            with self.assertRaises(SystemExit):
                N.load_rows(self._write([dict(ok, **bad)]))
        with self.assertRaises(SystemExit):
            N.load_rows(self._write([ok, ok]))

    def test_write_universe_keeps_design_and_stems_by_group(self):
        d = tempfile.mkdtemp()
        design = os.path.join(d, "design.jsonl")
        with open(design, "wb") as f:
            f.write(b'{"label": "x", "hex": "01", "source": "s", "transport": "udp"}\n\n')
        rows = [{"family": "C1", "id": "r1", "group": "g1", "fold": "A", "label": "pos", "transport": "udp", "hex": "02"},
                {"family": "C1", "id": "m1", "group": "g1", "fold": "A", "label": "bang", "transport": "udp", "hex": "03"},
                {"family": "C10", "id": "o", "group": "h", "fold": "B", "label": "pos", "transport": "udp", "hex": "04"}]
        out = os.path.join(d, "u.jsonl")
        n, mine = N.write_universe(design, rows, "C1", out)
        lines = [json.loads(x) for x in open(out) if x.strip()]
        self.assertEqual((n, len(mine), len(lines)), (1, 2, 3))
        self.assertEqual(lines[0]["label"], "x")
        self.assertEqual([x["label"] for x in lines[1:]], [N.pos_label("C1"), N.BANG_LABEL])
        self.assertEqual({x["source"].rsplit("/", 1)[0] for x in lines[1:]}, {"newdev id=g1"})


class Bars(unittest.TestCase):
    def _rules(self, fit=(0, 10), design=0):
        return {"A_fit": fit, "B_fit": fit, "A_design_accept": design, "B_design_accept": 0,
                "A_design_bang_accept": 0, "B_design_bang_accept": 0}

    def test_pass_and_each_bar(self):
        rows = [dec("pos", "g1", True, shuffled=[False]), dec("pos", "g2", True, shuffled=[False]),
                dec("pos", "g3", False, memorise=True, shuffled=[True]), dec("bang", "g1", False, edits=["sub"]),
                dec("bang", "g2", False, memorise=True, edits=["ins"])]
        rows[3][1]["shuffled"] = [False]
        rows[4][1]["shuffled"] = [False]
        m = N.family_metrics(rows, self._rules(), 0, 1)
        self.assertEqual(m["learner"]["recall"], [2, 3])
        self.assertEqual(m["learner"]["groups_recall_ge_half"], 2)
        self.assertEqual(m["learner"]["bang_accept_with_indel"], [0, 1])
        b = m["bars"]
        self.assertTrue(b["B1"] and b["B2"] and b["B3"] and b["B4a"] and b["B4b"])
        # B3: a new design FP outside b0's mis-accepted rows fails; inside them it does not
        self.assertFalse(N.family_metrics(rows, self._rules(design=0b100), 0, 1)["bars"]["B3"])
        self.assertTrue(N.family_metrics(rows, self._rules(design=0b100), 0b100, 1)["bars"]["B3"])
        # B4b: a draw equal on recall is not beaten
        tie = [(r, dict(v, shuffled=[v["learner"]])) for r, v in rows]
        self.assertFalse(N.family_metrics(tie, self._rules(), 0, 1)["bars"]["B4b"])
        # B2: '!' acceptance above min(train-fit + 0.05, 0.20)
        hi = rows[:3] + [(rows[3][0], dict(rows[3][1], learner=True)), rows[4]]
        self.assertFalse(N.family_metrics(hi, self._rules(), 0, 1)["bars"]["B2"])
        # B1: half the groups need group recall >= 0.5
        low = [dec("pos", "g1", True), dec("pos", "g2", False), dec("pos", "g3", False), dec("pos", "g1", True)]
        self.assertFalse(N.family_metrics(low, self._rules(), 0, 0)["bars"]["B1"])

    def test_dropped_rows_not_scored(self):
        rows = [dec("pos", "g", True), ({"label": "bang", "group": "g"}, {"dropped_near_training": True})]
        m = N.family_metrics(rows, self._rules(), 0, 0)
        self.assertEqual(m["held_out_bang"], 0)
        self.assertEqual(m["dropped_test_bang_near_training"], 1)

    def test_outcome_order(self):
        ok = {"metrics": {"bars": {"B1": True, "B2": True, "B3": True, "B4a": True, "B4b": True}}}
        self.assertEqual(N.outcome({"C1": ok, "C10": ok}), N.OUTCOMES[-1])
        self.assertEqual(N.outcome({"C1": {"outcome": "not run (coverage)"}, "C10": {"outcome": "not run (operational)"}}),
                         "not run (operational)")
        nb = {"metrics": {"bars": dict(ok["metrics"]["bars"], B1=False, B2=False)}}
        self.assertEqual(N.outcome({"C1": ok, "C10": nb}), "no learning")
        pc = {"metrics": {"bars": dict(ok["metrics"]["bars"], B3=False, B4a=False)}}
        self.assertEqual(N.outcome({"C1": pc, "C10": ok}), "learning at a precision cost")
        na = {"metrics": {"bars": dict(ok["metrics"]["bars"], B4b=False)}}
        self.assertEqual(N.outcome({"C1": ok, "C10": na}), "not attributable")


if __name__ == "__main__":
    unittest.main()
