#!/usr/bin/env python3
"""Tests of m_rel on SYNTHETIC payloads (invented layouts, no real traffic and no real protocol)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import core  # noqa: E402
import m_rel  # noqa: E402


class FakeTask:
    def __init__(self, rows, npos, units=None):
        """rows: list of (payload, transport); the first npos rows are the training positives."""
        self.U = core.Universe([{"msg": m, "transport": t} for m, t in rows])
        self.pos = (1 << npos) - 1
        self.neg = self.U.all & ~self.pos
        self.train = self.U.all
        self.bang = self.neg
        self.unit = list(units) if units is not None else list(range(len(rows)))
        self.cls = [0] * len(rows)


def noise(seed, n):
    """n deterministic pseudo-random bytes (a small linear congruential generator)."""
    out = bytearray()
    x = seed * 2654435761 % (1 << 32)
    for _ in range(n):
        x = (x * 1103515245 + 12345) % (1 << 31)
        out.append((x >> 16) & 0xFF)
    return bytes(out)


def kind_a(i):
    """byte 1 == 0x11: always 12 bytes, bytes 4..7 are zero."""
    return bytes([0x7E, 0x11]) + noise(i, 2) + bytes(4) + noise(100 + i, 4)


def kind_b(i, extra=None):
    """byte 1 == 0x22: byte 2 holds len - 6, bytes 4..7 are arbitrary non-zero bytes."""
    body = bytes(x | 1 for x in noise(200 + i, 4 + (i * 3) % 7 if extra is None else extra))
    return bytes([0x7E, 0x22, len(body) - 2, 0x09]) + body


def kind_c(i):
    """byte 1 == 0x33: always 9 bytes."""
    return bytes([0x7E, 0x33]) + bytes(x | 1 for x in noise(300 + i, 7))


def typed_family():
    pos = [kind_a(i) for i in range(8)] + [kind_b(i) for i in range(8)] + [kind_c(i) for i in range(4)]
    return [(m, "tcp") for m in pos]


def holds_all(atoms, msg, tr="tcp"):
    return all(core.holds(a, msg, tr) for a, _ in atoms)


class Evaluators(unittest.TestCase):
    def test_keyed_default_accept(self):
        a = ("kif", ("kb", 1, 5), ("lset", frozenset((4,))))
        self.assertTrue(core.holds(a, bytes([0, 5, 0, 0]), "tcp"))
        self.assertFalse(core.holds(a, bytes([0, 5, 0, 0, 0]), "tcp"))
        self.assertTrue(core.holds(a, bytes([0, 6, 0, 0, 0]), "tcp"))      # unseen key value
        self.assertTrue(core.holds(a, bytes([0]), "tcp"))                  # too short to carry the key
        t = ("kif", ("ktr", "udp"), ("lset", frozenset((2,))))
        self.assertTrue(core.holds(t, b"abc", "tcp"))
        self.assertFalse(core.holds(t, b"abc", "udp"))
        b = ("kif", ("kbit", 0, 4, 4), ("z", 1, 3))
        self.assertTrue(core.holds(b, bytes([3, 9, 9]), "tcp"))
        self.assertFalse(core.holds(b, bytes([4, 0, 9]), "tcp"))
        self.assertTrue(core.holds(b, bytes([7, 0, 0, 9]), "tcp"))

    def test_zero_region_ignores_bytes_beyond_the_end(self):
        self.assertTrue(core.holds(("z", 2, 6), bytes([9, 9, 0]), None))
        self.assertTrue(core.holds(("z", 2, 6), bytes([9, 9]), None))
        self.assertFalse(core.holds(("z", 2, 6), bytes([9, 9, 0, 0, 0, 1]), None))

    def test_relations(self):
        self.assertTrue(core.holds(("sum", 1, 2, 3), bytes([9, 2, 1, 7, 7, 7]), None))
        self.assertFalse(core.holds(("sum", 1, 2, 3), bytes([9, 2, 2, 7, 7, 7]), None))
        self.assertFalse(core.holds(("sum", 1, 2, 3), bytes([9, 2]), None))
        self.assertTrue(core.holds(("fd", 0, 1, "big", 2, 1, "big", -5), bytes([1, 0, 6]), None))
        self.assertFalse(core.holds(("fd", 0, 1, "big", 2, 1, "big", -5), bytes([1, 0, 7]), None))
        self.assertTrue(core.holds(("fd", 0, 1, "big", 2, 1, "big", -5), bytes([1, 0]), None))
        self.assertTrue(core.holds(("cnt", 0, 1, "big", 4, 2), bytes([2]) + bytes(9), None))
        self.assertFalse(core.holds(("cnt", 0, 1, "big", 4, 2), bytes([2]) + bytes(8), None))
        self.assertFalse(core.holds(("cnt", 3, 2, "big", 4, 2), bytes(4), None))


class Keyed(unittest.TestCase):
    def setUp(self):
        self.rows = typed_family()
        self.task = FakeTask(self.rows, len(self.rows))
        self.atoms = m_rel.mine_rel(self.task)

    def test_every_atom_is_an_invariant_of_the_positives(self):
        self.assertTrue(self.atoms)
        for fn in (m_rel.mine_rel, m_rel.mine_rel_all, m_rel.mine_rel_bits):
            for a, meta in fn(self.task):
                for m, tr in self.rows:
                    self.assertTrue(core.holds(a, m, tr), (a, m))
                self.assertEqual(self.task.pos & ~self.task.U.mask(a), 0)
                self.assertGreaterEqual(meta["u"], 1)
                self.assertIn("kind", meta)
                self.assertIn("nu", meta)
                hash(a)

    def test_finds_the_per_kind_constraints(self):
        cons = {(a[1], a[2]) for a, meta in self.atoms if a[0] == "kif"}
        self.assertIn((("kb", 1, 0x11), ("lset", frozenset((12,)))), cons)
        self.assertIn((("kb", 1, 0x33), ("lset", frozenset((9,)))), cons)
        self.assertIn((("kb", 1, 0x11), ("z", 4, 8)), cons)
        self.assertIn((("kb", 1, 0x22), ("lf", 2, 1, "big", 6, "eq")), cons)
        for a, meta in self.atoms:
            if a[0] == "kif" and a[1] == ("kb", 1, 0x11):
                self.assertEqual(meta["u"], 8)
                self.assertEqual(meta["nu"], 20)
                self.assertGreaterEqual(meta["sig"], m_rel.SIG_MIN)

    def test_rejects_near_misses_and_accepts_new_members(self):
        good_a, good_b, good_c = kind_a(50), kind_b(51), kind_c(52)
        for m in (good_a, good_b, good_c):
            self.assertTrue(holds_all(self.atoms, m))
        self.assertFalse(holds_all(self.atoms, good_a + b"\x01"))                       # wrong length for its kind
        self.assertFalse(holds_all(self.atoms, good_a[:5] + b"\x01" + good_a[6:]))      # non-zero in the zero region
        self.assertFalse(holds_all(self.atoms, good_b + b"\x01"))                       # length byte no longer fits
        self.assertFalse(holds_all(self.atoms, good_c[:-1]))
        unseen = bytes([0x7E, 0x44]) + noise(77, 15)
        self.assertTrue(all(core.holds(a, unseen, "tcp") for a, _ in self.atoms if a[0] == "kif"))

    def test_support_is_counted_in_units(self):
        # the same rows, but each kind collapsed into ONE unit: no key value has two units, nothing keyed is believed
        units = [0] * 8 + [1] * 8 + [2] * 4
        atoms = m_rel.mine_rel(FakeTask(self.rows, len(self.rows), units))
        self.assertEqual([a for a, _ in atoms if a[0] == "kif"], [])

    def test_deterministic_and_bounded(self):
        again = m_rel.mine_rel(FakeTask(typed_family(), len(self.rows)))
        self.assertEqual(self.atoms, again)
        self.assertLessEqual(len(self.atoms), m_rel.MAX_ATOMS)

    def test_weak_candidates_are_marked_not_emitted(self):
        strong = {a for a, _ in self.atoms}
        every = m_rel.mine_rel_all(self.task)
        self.assertTrue(strong <= {a for a, _ in every})
        for a, meta in every:
            if a[0] == "kif":
                self.assertEqual(meta["sub"].endswith("-"), a not in strong)

    def test_single_unit_gives_nothing(self):
        self.assertEqual(m_rel.mine_rel(FakeTask(self.rows[:3], 3, [0, 0, 0])), [])
        self.assertEqual(m_rel.mine_rel(FakeTask(self.rows, 0)), [])

    def test_key_that_is_the_length_byte_is_not_restated(self):
        # byte 0 is the payload length for every positive; "byte 0 == v -> length v" would only restate that
        rows = []
        for i in range(12):
            body = bytes(x | 1 for x in noise(400 + i, 3 + i % 3))
            rows.append((bytes([len(body) + 1]) + body, "tcp"))
        atoms = m_rel.mine_rel_all(FakeTask(rows, len(rows)))
        self.assertEqual([a for a, _ in atoms if a[0] == "kif" and a[2][0] == "lset"], [])


class LengthDependency(unittest.TestCase):
    @staticmethod
    def rows(broken):
        """byte 0 is the key: three values in 4 units each, each with its own length; one value in a single unit."""
        rows, units = [], []
        for key, ln in ((0x61, 6), (0x62, 9), (0x63, 11)):
            for i in range(4):
                rows.append((bytes([key]) + bytes(x | 1 for x in noise(1000 + key * 8 + i, ln - 1)), "tcp"))
                units.append(len(units))
        rows.append((bytes([0x64]) + bytes(x | 1 for x in noise(1100, 6)), "tcp"))
        units.append(len(units))
        if broken:      # one more single-unit key value, whose two rows have different lengths
            u = len(units)
            for ln in (8, 10):
                rows.append((bytes([0x65]) + bytes(x | 1 for x in noise(1200 + ln, ln - 1)), "tcp"))
                units.append(u)
        return rows, units

    def single_unit_lengths(self, broken):
        rows, units = self.rows(broken)
        atoms = m_rel.mine_rel(FakeTask(rows, len(rows), units))
        for a, _ in atoms:
            for m, tr in rows:
                self.assertTrue(core.holds(a, m, tr), a)
        return [(a, meta) for a, meta in atoms if a[0] == "kif" and a[2][0] == "lset" and meta["u"] == 1]

    def test_single_unit_key_value_follows_a_complete_dependency(self):
        got = self.single_unit_lengths(False)
        self.assertEqual([a for a, _ in got], [("kif", ("kb", 0, 0x64), ("lset", frozenset((7,))))])
        self.assertEqual(got[0][1]["n1"], 1)

    def test_a_key_value_with_two_lengths_breaks_the_dependency(self):
        self.assertEqual(self.single_unit_lengths(True), [])


class TransportKey(unittest.TestCase):
    def test_length_prefix_on_one_transport_only(self):
        rows = []
        for i in range(8):
            body = bytes([0x40 + i % 3]) + bytes(x | 0x80 for x in noise(500 + i, 5 + i))
            rows.append((bytes([0, len(body) + 2]) + body, "tcp"))
            rows.append((body + bytes(x | 0x80 for x in noise(600 + i, i % 4)), "udp"))
        task = FakeTask(rows, len(rows))
        atoms = m_rel.mine_rel(task)
        self.assertIn(("kif", ("ktr", "tcp"), ("lf", 0, 2, "big", 0, "eq")), [a for a, _ in atoms])
        for a, _ in atoms:
            for m, tr in rows:
                self.assertTrue(core.holds(a, m, tr), a)
        self.assertFalse(holds_all(atoms, rows[0][0] + b"\x80", "tcp"))


class Relations(unittest.TestCase):
    def test_field_difference(self):
        rows = []
        for i in range(10):
            a = 20 + 7 * i
            rows.append((bytes([0x51, a, 0x00, a - 5]) + noise(700 + i, 3 + i % 4), "udp"))
        atoms = m_rel.mine_rel(FakeTask(rows, len(rows)))
        self.assertIn(("fd", 1, 1, "big", 3, 1, "big", 5), [a for a, _ in atoms])
        meta = [m for a, m in atoms if a[0] == "fd"][0]
        self.assertEqual((meta["kind"], meta["sub"], meta["u"], meta["nv"]), ("fd", "diff", 10, 10))
        self.assertFalse(holds_all(atoms, bytes([0x51, 30, 0, 26, 1, 2, 3]), "udp"))

    def test_byte_relation_survives_a_wider_non_zero_difference(self):
        # two 2-byte fields differing by 3 (no carry); the relation between their low bytes is stated on its own as well
        rows = []
        for i in range(10):
            v = 0x0110 + 0x0107 * i
            rows.append((bytes([0x54]) + v.to_bytes(2, "big") + bytes([0]) + (v + 3).to_bytes(2, "big")
                         + noise(1300 + i, 2 + i % 3), "udp"))
        got = [a for a, _ in m_rel.mine_rel(FakeTask(rows, len(rows)))]
        self.assertIn(("fd", 1, 2, "big", 4, 2, "big", -3), got)
        self.assertIn(("fd", 2, 1, "big", 5, 1, "big", -3), got)

    def test_sum_of_consecutive_length_bytes(self):
        rows = []
        for i in range(10):
            la, lb, lc = 1 + i % 4, (i * 5) % 6, 2 + (i * 3) % 5
            rows.append((bytes([0x52, la, lb, lc]) + bytes(x | 1 for x in noise(800 + i, la + lb + lc)), "udp"))
        atoms = m_rel.mine_rel(FakeTask(rows, len(rows)))
        self.assertIn(("sum", 1, 3, 4), [a for a, _ in atoms])
        self.assertFalse(holds_all(atoms, rows[0][0] + b"\x01", "udp"))
        self.assertTrue(holds_all(atoms, bytes([0x52, 2, 0, 1, 9, 9, 9]), "udp"))

    def test_count_times_record_size(self):
        rows = []
        for i in range(9):
            cnt = 1 + i % 5
            rows.append((bytes([0x53, cnt, 0x10 + i]) + bytes(x | 1 for x in noise(900 + i, 4 * cnt)), "udp"))
        atoms = m_rel.mine_rel(FakeTask(rows, len(rows)))
        self.assertIn(("cnt", 1, 1, "big", 4, 3), [a for a, _ in atoms])
        self.assertFalse(holds_all(atoms, rows[0][0] + b"\x01\x01", "udp"))


if __name__ == "__main__":
    unittest.main()
