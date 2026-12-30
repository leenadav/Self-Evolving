"""Self-tests of F1b's counting evaluator and read trace (core/kinds_target.py): the same boolean as kinds.holds on the whole enumerated
space of small sizes, a deterministic count, first-need-only charging, and the trace property (a byte not read cannot change the result).
python3 -B tests/test_f1b_target.py   (no oracle, no numpy)"""
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from core import kinds as K
from core import kinds_target as T

SMALL = dict(KMAX=2, W=(1, 2), VMAX=8, SIZE_MAX=5, EVAL_CAP=10 ** 7)


def items(r, n):
    out = []
    for _ in range(n):
        body = bytes(r.randrange(256) for _ in range(r.randrange(0, 9)))
        out.append(bytes([len(body) + 1]) + body)
    out += [b"", b"\x00", b"\x01\x01\x01\x01", bytes(range(8))]
    return out


def space(seeds):
    cfg = K.KindConfig(**SMALL)
    memo = {}
    for size in range(1, cfg.SIZE_MAX + 1):
        for s in K.statements(cfg, size, seeds, memo=memo):
            if not K.unfit(s):
                yield s


class Target(unittest.TestCase):
    def setUp(self):
        r = random.Random("f1b target test")
        self.xs = items(r, 24)
        self.progs = list(space(self.xs[:3]))

    def test_same_boolean_as_kinds_on_the_whole_small_space(self):
        self.assertGreater(len(self.progs), 1000)
        for s in self.progs:
            for x in self.xs:
                self.assertEqual(T.Eval().holds(s, x), K.holds(s, x), (K.text(s), x))

    def test_count_is_deterministic_and_positive(self):
        for s in self.progs[:500]:
            a, b = T.Eval(), T.Eval()
            a.holds(s, self.xs[0]); b.holds(s, self.xs[0])
            self.assertEqual(a.n, b.n); self.assertGreater(a.n, 0)

    def test_work_charges_the_first_need_only(self):
        w = T.Work()
        s = self.progs[-1]
        w.holds(s, self.xs[1]); first = w.n
        w.holds(s, self.xs[1]); w.holds(s, bytes(self.xs[1]))   # an equal item is the same pair
        self.assertEqual(w.n, first)
        w.holds(s, self.xs[2]); self.assertGreaterEqual(w.n, first)

    def test_work_stage_split_sums_to_total(self):
        w = T.Work()
        for s in self.progs[:50]:
            w.holds(s, self.xs[0])
        w.set_stage("dedupe")
        for s in self.progs[:80]:
            w.holds(s, self.xs[3])
        w.charge(5)
        self.assertEqual(sum(v for k, v in w.by_stage.items() if not k.startswith("units_")), w.n)
        self.assertEqual(w.by_stage["units_dedupe"], 5)

    def test_work_cap(self):
        w = T.Work(cap=10)
        while not w.over():
            w.charge(3)
        self.assertEqual(w.n, 12)

    def test_unread_byte_never_changes_the_result(self):
        r = random.Random("f1b unread")
        for s in self.progs[::7]:
            for x in self.xs:
                if not x:
                    continue
                rd, _ = T.reads(s, x)
                want = T.Eval().holds(s, x)
                for p in range(len(x)):
                    if p in rd:
                        continue
                    y = bytearray(x); y[p] = (y[p] + 1 + r.randrange(255)) % 256
                    self.assertEqual(T.Eval().holds(s, bytes(y)), want, (K.text(s), x, p))


if __name__ == "__main__":
    unittest.main()
