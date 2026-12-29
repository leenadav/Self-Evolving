"""Invented data only. The per-format table shortcut must equal the learner's own tables, and no rule may use a held-out row."""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bench as B  # noqa: E402
from core import holds  # noqa: E402


def rows(seed=1):
    r, out = random.Random(seed), []
    for f, head in (("aa", b"\x01\x02AB"), ("bb", b"\x01\x02CD"), ("cc", b"<x a='1'>")):
        for i in range(24):
            s = "s%d.org" % (i % 11)
            out.append({"id": len(out), "y": f, "site": s, "fold": B.site_fold(s),
                        "msg": head + bytes(r.randrange(256) for _ in range(20 + i))})
    return out


def near(t, a, b):
    """Equal up to float summation order (the full bench splits some count cells by a feature this prior never reads)."""
    if isinstance(a, dict):
        t.assertEqual(sorted(map(repr, a)), sorted(map(repr, b)))
        for k in a:
            near(t, a[k], b[k])
    else:
        t.assertEqual(len(a), len(b))
        for x, y in zip(a, b):
            t.assertAlmostEqual(x, y, places=8)


class T(unittest.TestCase):
    def test_tables_equal(self):
        b = B.FileBench(rows())
        train = b.U.all & ~b.fold_masks("aa")[0]
        B.seed_stats(b, train, "aa")
        fast = B.engine(b)
        got, own = dict(fast._stats), dict(fast._own)
        B.nested._W["B"] = None
        slow = B.engine(b)
        self.assertIsNot(fast, slow)
        for lab, pos in got:
            w = slow.stat(lab, b.U.all & ~train)
            g = got[(lab, pos)]
            for x, y in ((g.all, w.all), (g.kind, w.kind), (g.cls, w.cls)):
                near(self, x, y)
        for pos, g in own.items():
            w = slow.own_stat(pos)
            for x, y in ((g.all, w.all), (g.kind, w.kind), (g.cls, w.cls)):
                near(self, x, y)

    def test_held_out_rows_do_not_change_a_rule(self):
        a = rows()
        k = B.FileBench(a).fold_masks("aa").index(max(B.FileBench(a).fold_masks("aa")))
        c = [dict(r, msg=b"\xff" * 40, y="cc") if r["fold"] == k else r for r in a]
        ra, rc = B.FileBench(a), B.FileBench(c)
        self.assertEqual(B.learn(ra, ra.U.all & ~ra.fold_masks("aa")[k], "aa"), B.learn(rc, rc.U.all & ~rc.fold_masks("aa")[k], "aa"))

    def test_holds_equals_rule_mask(self):
        a = rows()
        b = B.FileBench(a)
        rule = B.learn(b, b.U.all, "aa")
        self.assertTrue(rule)
        got = sum(1 << i for i, r in enumerate(a) if any(all(holds(t, r["msg"], "file") for t in c) for c in rule))
        self.assertEqual(got, b.U.rule_mask(rule))

    def test_learns_separable(self):
        b = B.FileBench(rows())
        m, _ = B.cross(b, "aa")
        self.assertEqual(m & ~b.label_mask["aa"], 0)
        self.assertGreater((m & b.label_mask["aa"]).bit_count(), 20)


if __name__ == "__main__":
    unittest.main()
