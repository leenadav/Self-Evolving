#!/usr/bin/env python3
"""Tests of xc_prior on SYNTHETIC payloads (invented layouts, no real traffic and no real protocol)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import core  # noqa: E402
import learn  # noqa: E402
import xc_prior  # noqa: E402
from mine import mine  # noqa: E402


def noise(seed, n):
    """n deterministic pseudo-random bytes (a small linear congruential generator)."""
    out = bytearray()
    x = seed * 2654435761 % (1 << 32)
    for _ in range(n):
        x = (x * 1103515245 + 12345) % (1 << 31)
        out.append((x >> 16) & 0xFF)
    return bytes(out)


class FakeData:
    def __init__(self, rows):
        self.rows = rows


class FakeBench:
    """The part of harness.Bench that learn.Engine uses. fams: {name: [payload per unit]}; one row per unit."""

    def __init__(self, fams):
        rows = []
        for name in sorted(fams):
            for j, m in enumerate(fams[name]):
                rows.append({"msg": m, "transport": "t", "label": name, "unit": "%s/%d" % (name, j)})
        self.data = FakeData(rows)
        self.U = core.Universe(rows)
        self.n = len(rows)
        self.unit = list(range(len(rows)))
        self.unit_mask = [1 << i for i in range(len(rows))]
        self.bang = 0
        self.cls = [0] * len(rows)
        self.label_mask = {}
        for i, r in enumerate(rows):
            self.label_mask[r["label"]] = self.label_mask.get(r["label"], 0) | (1 << i)


def stable(seed, units=6):
    """Invented layout: 4 constant bytes, then 8 bytes that each alternate between two values with the unit parity."""
    head = noise(seed, 4)
    a, b = noise(seed + 1, 8), bytes(x ^ 0x5A for x in noise(seed + 1, 8))
    return [head + (a if i % 2 == 0 else b) for i in range(units)]


def drifting(seed, units=6):
    """Invented layout: 4 constant bytes, then 8 bytes that are constant within a pair of units and change between pairs."""
    head = noise(seed, 4)
    return [head + noise(seed + 10 + i // 2, 8) for i in range(units)]


def pool():
    fams = {"s%d" % j: stable(100 + 7 * j) for j in range(5)}
    fams["target"] = drifting(900)
    return fams


class TestPool(unittest.TestCase):
    def setUp(self):
        self.B = FakeBench(pool())

    def test_reproduces_stock_good_turing(self):
        stock = learn.Engine(self.B, (mine,), prior_kind="gt")
        mine_x = xc_prior.XEngine(self.B, (mine,))
        pos = self.B.label_mask["target"]
        p0 = stock.prior(exclude=("target",), removed=pos)
        p1 = mine_x.prior(exclude=("target",), removed=pos)
        atoms = stock.mined(pos)
        self.assertTrue(atoms)
        for a, keys, m, meta, slot in atoms:
            self.assertAlmostEqual(p0.q(keys), p1.q(keys), places=12)
        self.assertIs(mine_x.task_prior(p1, pos), p1)          # no own table, no similarity: the pool itself

    def test_excluded_families_are_not_in_the_pool(self):
        E = xc_prior.XEngine(self.B, (mine,))
        full = E.prior()
        part = E.prior(exclude=("target", "s0"))
        self.assertEqual(len(full.parts) - len(part.parts), 2)
        banned = {id(E.stat("target")), id(E.stat("s0"))}
        self.assertFalse(banned & {id(s) for s, _ in part.parts})

    def test_own_table_raises_risk_of_a_class_that_drifts_in_the_training_units(self):
        E = xc_prior.XEngine(self.B, (mine,), w_own=64.0)
        pos = self.B.label_mask["target"]
        train = pos & ~self.B.unit_mask[max(core.bits(pos))]          # hold one unit out: it must not matter
        base = E.prior(exclude=("target",), removed=pos)
        own = E.task_prior(base, train)
        self.assertIsNot(own, base)
        body = [(a, keys) for a, keys, m, meta, slot in E.mined(train) if a[0] == "b" and 4 <= a[1] < 12]
        self.assertTrue(body)
        up = sum(1 for a, keys in body if own.q(keys) > base.q(keys) + 1e-9)
        self.assertEqual(up, len(body))
        # the own table is a function of the training positives only
        self.assertIs(E.own_stat(train), E.own_stat(train))
        self.assertEqual(E.own_stat(train).all[xc_prior.NG], xc_prior.TabStat(E._build_table(None, train).get("gt", {})).all[xc_prior.NG])

    def test_own_table_needs_two_units(self):
        E = xc_prior.XEngine(self.B, (mine,), w_own=8.0)
        pos = self.B.label_mask["target"]
        one = pos & -pos
        base = E.prior(exclude=("target",), removed=pos)
        p = E.task_prior(base, one)
        for a, keys, m, meta, slot in E.mined(one):
            self.assertAlmostEqual(p.q(keys), base.q(keys), places=12)


class TestCountTables(unittest.TestCase):
    def test_bucket_variant(self):
        B = FakeBench(pool())
        stock = learn.Engine(B, (mine,), prior_kind="bucket")
        E0 = xc_prior.XEngine(B, (mine,), kind="bucket")
        E1 = xc_prior.XEngine(B, (mine,), kind="bucket", w_own=64.0)
        pos = B.label_mask["target"]
        p = stock.prior(exclude=("target",), removed=pos)
        b0, b1 = E0.prior(exclude=("target",), removed=pos), E1.prior(exclude=("target",), removed=pos)
        self.assertIs(E0.task_prior(b0, pos), b0)
        own = E1.task_prior(b1, pos)
        changed = 0
        for a, keys, m, meta, slot in stock.mined(pos):
            self.assertAlmostEqual(p.q(keys), b0.q(keys), places=12)
            self.assertTrue(0.0 <= own.q(keys) <= 1.0)
            changed += abs(own.q(keys) - b1.q(keys)) > 1e-9
        self.assertGreater(changed, 0)


class TestInstall(unittest.TestCase):
    def test_install_registers_and_routes(self):
        import nested
        saved = (nested.engine, nested.make_learner, dict(nested.ENGINES), dict(nested._W))
        try:
            B = FakeBench(pool())
            nested._W["B"], nested._W["E"] = B, {}
            names = xc_prior.install(nested, {"xc-test": ((("mine", "mine"),), {"w_own": 4.0})})
            self.assertEqual(names, ("xc-test",))
            E = nested.engine("xc-test")
            self.assertIsInstance(E, xc_prior.XEngine)
            self.assertIs(nested.engine("xc-test"), E)
            pos = B.label_mask["target"]
            base = E.prior(exclude=("target",), removed=pos)

            class T:                                    # the fields of harness.Task that the learner reads
                pass
            t = T()
            t.pos, t.neg, t.ctx = pos, B.U.all & ~pos, base
            rule = nested.make_learner(E, 0.1, 0)(t)
            self.assertEqual(len(rule), 1)
            self.assertEqual(B.U.rule_mask(rule) & pos, pos)          # a conjunction of invariants keeps its own positives
        finally:
            nested.engine, nested.make_learner = saved[0], saved[1]
            nested.ENGINES.clear()
            nested.ENGINES.update(saved[2])
            nested._W.clear()
            nested._W.update(saved[3])


class TestSimilarity(unittest.TestCase):
    def test_bhattacharyya(self):
        p = {"a": 0.5, "b": 0.5}
        self.assertAlmostEqual(xc_prior.bhattacharyya(p, p), 1.0)
        self.assertAlmostEqual(xc_prior.bhattacharyya(p, {"c": 1.0}), 0.0)
        self.assertAlmostEqual(xc_prior.bhattacharyya(p, {"a": 1.0}), 0.5 ** 0.5)

    def test_weights_have_mean_one(self):
        B = FakeBench(pool())
        E = xc_prior.XEngine(B, (mine,), gamma=4.0, level="cls")
        pos = B.label_mask["target"]
        base = E.prior(exclude=("target",), removed=pos)
        p = E.task_prior(base, pos)
        live = [w for s, w in p.parts if s.all[xc_prior.NG] > 0.0]
        self.assertEqual(len(live), 5)
        self.assertAlmostEqual(sum(live) / len(live), 1.0, places=9)


class TestJackknife(unittest.TestCase):
    def test_mask_atom_is_stable_where_the_value_set_is_not(self):
        # byte 4 takes a different value in every unit, but only its low three bits vary: the value SET has eight
        # single-unit values, while the bit MASK re-fitted without any one unit still accepts that unit
        fam = [noise(5, 4) + bytes([0x40 | i]) + noise(6, 3) for i in range(8)]
        B = FakeBench({"x": fam, "y": stable(300)})
        E = xc_prior.XEngine(B, (mine,), loo=1)
        raw = {a: keys for a, keys, m, meta, slot in learn.Engine.mined(E, B.label_mask["x"])}
        jk = {a: keys for a, keys, m, meta, slot in E.mined(B.label_mask["x"])}
        vals = [a for a in raw if a[0] == "b" and a[1] == 4]
        mask = [a for a in raw if a[0] == "bm" and a[1] == 4]
        self.assertEqual(len(vals), 1)
        self.assertEqual(len(mask), 1)
        self.assertEqual(raw[mask[0]][3], 8)
        self.assertEqual(jk[mask[0]][3], 0)
        self.assertEqual(jk[vals[0]][3], 8)
        self.assertEqual(jk[vals[0]][:3], raw[vals[0]][:3])


if __name__ == "__main__":
    unittest.main()
