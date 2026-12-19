#!/usr/bin/env python3
"""Tests of xd_cover on SYNTHETIC rows (invented payloads, no real traffic and no real protocol)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import core  # noqa: E402
import learn  # noqa: E402
import xd_cover  # noqa: E402


class FakePrior:
    """q is looked up by the atom's key (here: the atom itself)."""

    def __init__(self, q):
        self._q = q

    def q(self, keys):
        return self._q[keys]


def world(payloads, qs):
    """payloads: list of bytes; qs: {atom: q}. Returns (U, mined) with mined shaped like Engine.mined()."""
    U = core.Universe([{"msg": m, "transport": "x"} for m in payloads])
    mined = [(a, a, U.mask(a), {"kind": a[0]}, a) for a in qs]
    return U, mined


# rows 0-1: positives (two groups). rows 2-3: one negative group that only the risky byte-2 invariant rejects.
# row 4: a second negative group rejected by the same risky invariant. row 5: a negative rejected by a reliable invariant.
ROWS = [bytes([1, 7, 3]), bytes([1, 8, 3]),
        bytes([1, 7, 9]), bytes([1, 8, 9]),
        bytes([1, 7, 5]),
        bytes([2, 7, 3])]
A_SAFE = ("b", 0, frozenset([1]))
A_RISKY = ("b", 2, frozenset([3]))
A_MID = ("b", 1, frozenset([7, 8]))
QS = {A_SAFE: 0.01, A_MID: 0.15, A_RISKY: 0.25}
POS = 0b000011
UNIT = [0, 1, 2, 2, 3, 4]


class NeedTest(unittest.TestCase):
    def test_need(self):
        self.assertEqual(xd_cover.need(0.9, None), 1)
        self.assertEqual(xd_cover.need(0.19, 0.2), 1)
        self.assertEqual(xd_cover.need(0.25, 0.2), 2)
        self.assertEqual(xd_cover.need(0.45, 0.2), 3)
        self.assertEqual(xd_cover.need(0.25, 0.1), 3)


class GatedBuildTest(unittest.TestCase):
    def setUp(self):
        self.U, self.mined = world(ROWS, QS)
        self.prior = FakePrior(QS)

    def test_plain_cover_is_reproduced_without_gate(self):
        for neg in (0b111100, 0b001100, 0b100000, 0):
            for tau in (0.0, 0.05, 0.2, 1.0):
                conj, cm = xd_cover.gated_build(self.mined, self.prior, tau, neg, self.U, UNIT, None)
                ref, rm = learn.build(self.mined, self.prior, tau, neg, self.U, 2, 1.0)
                self.assertEqual(set(conj), set(ref))
                self.assertEqual(cm, rm)

    def test_isolated_group_does_not_buy_a_risky_invariant(self):
        neg = 0b101100                                   # rows 2, 3 (one group) and row 5
        conj, cm = xd_cover.gated_build(self.mined, self.prior, 0.0, neg, self.U, UNIT, 0.2)
        self.assertIn(A_SAFE, conj)
        self.assertNotIn(A_RISKY, conj)
        self.assertEqual(cm & neg, 0b001100)             # the isolated group stays an accepted exception
        self.assertEqual(cm & POS, POS)

    def test_recurring_groups_buy_it(self):
        neg = 0b111100                                   # rows 2, 3 and row 4: two groups share the deviation
        conj, cm = xd_cover.gated_build(self.mined, self.prior, 0.0, neg, self.U, UNIT, 0.2)
        self.assertIn(A_RISKY, conj)
        self.assertEqual(cm & neg, 0)
        conj, cm = xd_cover.gated_build(self.mined, self.prior, 0.0, neg, self.U, UNIT, 0.1)   # now three groups needed
        self.assertNotIn(A_RISKY, conj)

    def test_rows_of_one_group_count_once(self):
        unit = [0, 1, 2, 2, 2, 4]                        # rows 2, 3, 4 are near-duplicates of each other
        conj, _ = xd_cover.gated_build(self.mined, self.prior, 0.0, 0b111100, self.U, unit, 0.2)
        self.assertNotIn(A_RISKY, conj)

    def test_hard_negatives_are_always_covered(self):
        neg = 0b101100
        conj, cm = xd_cover.gated_build(self.mined, self.prior, 0.0, neg, self.U, UNIT, 0.2, hard=0b000100)
        self.assertIn(A_RISKY, conj)
        self.assertEqual(cm & neg, 0)

    def test_core_atoms_enter_whatever_the_negatives(self):
        conj, cm = xd_cover.gated_build(self.mined, self.prior, 0.2, 0, self.U, UNIT, 0.2)
        self.assertEqual(set(conj), {A_SAFE, A_MID})
        self.assertEqual(cm & POS, POS)

    def test_unneeded_invariants_are_not_added(self):
        conj, _ = xd_cover.gated_build(self.mined, self.prior, 0.0, 0b100000, self.U, UNIT, 0.2)
        self.assertEqual(conj, [A_SAFE])


class LearnerTest(unittest.TestCase):
    def test_learner_and_install(self):
        U, mined = world(ROWS, QS)

        class E:
            pass
        E.U = U
        E.mined = staticmethod(lambda pos: mined)

        class Task:
            pos, neg, bang, unit, ctx = POS, 0b101100, 0b001100, UNIT, FakePrior(QS)
        rule = xd_cover.make_gated_learner(E, 0.0, 0.2)(Task)
        self.assertEqual(rule, [(A_SAFE,)])
        # exempt: row 5 is a valid message of another label, rows 2-3 are malformed: only the latter are charged
        Task.neg, Task.bang = 0b101100, 0b100000
        rule = xd_cover.make_gated_learner(E, 0.0, 0.2, exempt=1)(Task)
        self.assertIn(A_RISKY, rule[0])

        class Nested:
            COVERS = (0, 1, 2)
            make_learner = staticmethod(lambda E, tau, cover: "base-%d" % cover)
        xd_cover.install(Nested, codes=(120, 220))
        self.assertEqual(Nested.COVERS, (0, 1, 2, 120, 220))
        self.assertEqual(Nested.make_learner(E, 0.1, 2), "base-2")
        self.assertTrue(callable(Nested.make_learner(E, 0.1, 120)))


if __name__ == "__main__":
    unittest.main()
