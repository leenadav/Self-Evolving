#!/usr/bin/env python3
"""Tests of the nested tag-length-value miner on small SYNTHETIC payloads (an invented format, no real protocol)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import core  # noqa: E402
import m_tlv  # noqa: E402
from harness import Task  # noqa: E402


def rec(tag, *parts):
    """One record: 1-byte tag, 1-byte length, value (bytes or nested records)."""
    v = b"".join(parts)
    assert len(v) < 128
    return bytes([tag, len(v)]) + v


def esc(tag, v):
    """One record with the top-bit-escape length written in the two-byte form."""
    assert 128 <= len(v) < 256
    return bytes([tag, 0x81, len(v)]) + v


def make_task(pos, neg, transports=None):
    """pos: list of (payload, unit); neg: list of payloads. Returns (task, universe)."""
    rows = [{"msg": m, "transport": (transports or {}).get(i, "q")} for i, (m, _) in enumerate(pos)]
    rows += [{"msg": m, "transport": "q"} for m in neg]
    U = core.Universe(rows)
    unit = [u for _, u in pos] + [1000 + j for j in range(len(neg))]
    pm = (1 << len(pos)) - 1
    nm = U.all & ~pm
    um = {}
    for i, u in enumerate(unit):
        um[u] = um.get(u, 0) | (1 << i)
    return Task(U, pm, nm, U.all, nm, [0] * U.n, unit, um, 0), U


HDR = b"\x7a\x7b\x7c"


def family():
    """Header of 3 bytes, then one outer record 0x51 holding a leaf 0x52, a container 0x53 and optional leaves 0x54."""
    out = []
    for u, (a, b, extra) in enumerate([(b"\x09", b"hello", 0), (b"\x09", b"some longer text", 1), (b"\x0a", b"", 2),
                                       (b"\x09", b"xy", 3), (b"\x0a", b"abcdefgh", 1)]):
        inner = rec(0x53, rec(0x61, b), rec(0x62, b"\x01\x02"))
        body = rec(0x52, a) + inner + b"".join(rec(0x54, bytes([0x30 + j])) for j in range(extra))
        out.append((HDR + rec(0x51, body), u))
    return out


class ParseTest(unittest.TestCase):
    def test_u8_records(self):
        m = b"\x41\x02ab\x42\x00\x43\x01z"
        r = m_tlv.parse(m, 0, len(m), 1, "1", 0, 1, 0)
        self.assertEqual([(t, m[b:e]) for t, b, e, _ in r], [(b"\x41", b"ab"), (b"\x42", b""), (b"\x43", b"z")])
        self.assertIsNone(m_tlv.parse(m, 0, len(m) - 1, 1, "1", 0, 1, 0))
        self.assertEqual(m_tlv.parse(m, 3, 3, 1, "1", 0, 1, 3), ())

    def test_escape_length(self):
        v = bytes(range(200))
        m = esc(0x41, v) + rec(0x42, b"k")
        r = m_tlv.parse(m, 0, len(m), 1, "v", 0, 1, 0)
        self.assertEqual([(t, e - b) for t, b, e, _ in r], [(b"\x41", 200), (b"\x42", 1)])
        self.assertIsNone(m_tlv.parse(b"\x41\x80", 0, 2, 1, "v", 0, 1, 0))
        self.assertIsNone(m_tlv.parse(b"\x41\x85" + bytes(9), 0, 11, 1, "v", 0, 1, 0))

    def test_wide_inclusive_padded(self):
        w4, w3 = b"\xa1\xa2\xa3\xa4", b"\xb1\xb2\xb3"
        m = b"\x00\x06" + w4 + b"\x00\x03\xc1"
        r = m_tlv.parse(m, 0, len(m), 0, "2b", 1, 1, 0)
        self.assertEqual([m[b:e] for _, b, e, _ in r], [w4, b"\xc1"])
        self.assertIsNone(m_tlv.parse(b"\x00\x01", 0, 2, 0, "2b", 1, 1, 0))
        m = b"\x09\x01\x03\x00" + w3 + b"\x00" + b"\x09\x02\x04\x00" + w4
        r = m_tlv.parse(m, 0, len(m), 2, "2l", 0, 4, 0)
        self.assertEqual([m[b:e] for _, b, e, _ in r], [w3, w4])
        self.assertIsNone(m_tlv.parse(m[:7], 0, 7, 2, "2l", 0, 4, 0))

    def test_tree(self):
        m = rec(0x51, rec(0x52, b"\x09"), rec(0x53, rec(0x61, b"zz")))
        top = m_tlv.tree(((0,), 1, "1", 0, 1), m)
        self.assertEqual(len(top), 1)
        kids = top[0][3]
        self.assertEqual([k[0] for k in kids], [b"\x52", b"\x53"])
        self.assertIsNone(kids[0][3])
        self.assertEqual([k[0] for k in kids[1][3]], [b"\x61"])
        self.assertIsNone(m_tlv.tree(((0,), 1, "1", 0, 1), m[:-1]))
        self.assertIsNone(m_tlv.tree(((7,), 1, "1", 0, 1), b"abc"))


class MineTest(unittest.TestCase):
    def setUp(self):
        self.pos = family()
        good = self.pos[1][0]
        self.truncated = good[:-1]
        bad = bytearray(good)
        k = good.index(b"\x61")
        bad[k + 1] -= 1                      # inner length off by one, outer lengths untouched
        self.inner_bad = bytes(bad)
        self.neg = [self.truncated, self.inner_bad, b"plain text line\r\n", bytes(range(40)), HDR + b"\x51"]
        self.task, self.U = make_task(self.pos, self.neg)
        self.atoms = m_tlv.mine_tlv(self.task)

    def by_kind(self, kind):
        return [(a, me) for a, me in self.atoms if me["kind"] == kind]

    def test_invariants_and_meta(self):
        self.assertTrue(self.atoms)
        self.assertLessEqual(len(self.atoms), m_tlv.MAX_ATOMS)
        self.assertEqual(len({a for a, _ in self.atoms}), len(self.atoms))
        for a, me in self.atoms:
            hash(a)
            self.assertEqual(a[0], me["kind"])
            self.assertEqual(self.task.pos & ~self.U.mask(a), 0, a)
            self.assertEqual(me["nu"], 5)
            self.assertTrue(1 <= me["u"] <= me["nu"])
            for f in ("sub", "nsig", "depth", "ncont", "bits", "s", "tw", "lw"):
                self.assertIn(f, me)
            if me["kind"] in ("tlvL", "tlvB", "tlvT", "tlvK", "tlvN", "tlvg"):
                self.assertTrue(0 <= me["n1"] <= me["nv"])

    def test_structure_found(self):
        (a, me), = [x for x in self.by_kind("tlv") if x[1]["rank"] == 0]
        g = a[1][0]
        self.assertEqual((g[0], g[1], g[3], g[4]), ((3,), 1, 0, 1))
        self.assertEqual({x[2] for x in a[1]}, {"1", "v"})       # short lengths: u8 and escape are aliases
        self.assertGreaterEqual(me["depth"], 2)
        self.assertEqual(me["u"], 5)
        self.assertEqual(me["n1"], 0)
        keys = set().union(*[a[2] for a, _ in self.by_kind("tlvg")])
        self.assertIn((None, b"\x51"), keys)
        self.assertIn((b"\x51", b"\x53"), keys)
        self.assertNotIn((b"\x51", b"\x52"), keys)

    def test_rejections(self):
        i_trunc, i_bad = len(self.pos), len(self.pos) + 1
        tlv = [a for a, me in self.by_kind("tlv") if me["rank"] == 0][0]
        self.assertFalse(core.holds(tlv, self.truncated, "q"))
        self.assertTrue(core.holds(tlv, self.inner_bad, "q"))
        g_all = [a for a, me in self.by_kind("tlvg") if me["rank"] == 0 and (b"\x51", b"\x53") in a[2]]
        self.assertTrue(g_all)
        for a in g_all:
            self.assertFalse((self.U.mask(a) >> i_bad) & 1)
            self.assertFalse((self.U.mask(a) >> i_trunc) & 1)
        for a, _ in self.atoms:
            if a[0] in ("tlv", "tlvg", "tlvX"):
                self.assertFalse(core.holds(a, b"plain text line\r\n", "q"), a)

    def test_unseen_long_escape_is_accepted(self):
        tlv = [a for a, me in self.by_kind("tlv") if me["rank"] == 0][0]
        body = rec(0x52, b"\x09") + esc(0x53, rec(0x61, bytes(100)) + rec(0x62, bytes(40)))
        m = HDR + esc(0x51, body)
        self.assertTrue(core.holds(tlv, m, "q"))
        for a, _ in self.by_kind("tlvg"):
            self.assertTrue(core.holds(a, m, "q"))
            self.assertFalse(core.holds(a, m[:-1], "q"))

    def test_address_atoms(self):
        x = {a[2] for a, _ in self.by_kind("tlvX")}
        self.assertIn((b"\x51", b"\x53", b"\x61"), x)
        self.assertIn((b"\x51", 0), x)
        missing = HDR + rec(0x51, rec(0x52, b"\x09"), rec(0x53, rec(0x62, b"\x01\x02")))
        self.assertFalse(core.holds(("tlvX", self.atoms[0][0][1], (b"\x51", b"\x53", b"\x61")), missing, "q"))
        lens = {a[2]: (a[3], me) for a, me in self.by_kind("tlvL")}
        L, me = lens[(b"\x51", b"\x52")]
        self.assertEqual(L, frozenset({1}))
        self.assertEqual((me["u"], me["nv"], me["n1"]), (5, 1, 0))
        L, me = lens[(b"\x51", b"\x53", b"\x61")]
        self.assertEqual(me["nv"], 5)
        self.assertEqual(me["n1"], 5)
        n = {a[2]: (a[3], me) for a, me in self.by_kind("tlvN")}
        self.assertEqual(n[(b"\x51", b"\x53")][0], frozenset({2}))
        self.assertEqual(n[(b"\x51",)][0], frozenset({2, 3, 4, 5}))

    def test_degenerate_payloads_never_raise(self):
        probes = [b"", b"\x00", b"\x7f", b"\x80", b"\xff", b"\x51", b"\x51\x84", HDR, HDR + b"\x51\x84\xff\xff"]
        for a, _ in self.atoms:
            for m in probes:
                for tr in ("q", "other", None):
                    self.assertIn(core.holds(a, m, tr), (True, False))
            if a[0] in ("tlv", "tlvg", "tlvX"):
                self.assertFalse(core.holds(a, b"", "q"))
                self.assertFalse(core.holds(a, b"\x51", "q"))

    def test_evaluation_does_not_depend_on_the_caches(self):
        rows = [m for m, _ in self.pos] + self.neg
        warm = [[core.holds(a, m, "q") for m in rows] for a, _ in self.atoms]
        m_tlv._TREE.clear()
        m_tlv._TILES.clear()
        cold = [[core.holds(a, m, "q") for m in rows] for a, _ in self.atoms]
        self.assertEqual(warm, cold)

    def test_struct_subset(self):
        sub = m_tlv.mine_tlv_struct(self.task)
        self.assertTrue(sub)
        self.assertEqual({me["kind"] for _, me in sub} - m_tlv.STRUCT_KINDS, set())
        self.assertEqual([a for a, _ in sub], [a for a, me in self.atoms if me["kind"] in m_tlv.STRUCT_KINDS])

    def test_deterministic(self):
        again = m_tlv.mine_tlv(self.task)
        self.assertEqual([a for a, _ in again], [a for a, _ in self.atoms])
        self.assertEqual([me for _, me in again], [me for _, me in self.atoms])


class GateTest(unittest.TestCase):
    def test_no_structure_no_atoms(self):
        pos = [(b"GREETING one two\n", 0), (b"GREETING three\n", 1), (b"GREETING four five six\n", 2)]
        task, _ = make_task(pos, [b"zzz"])
        self.assertEqual(m_tlv.mine_tlv(task), [])

    def test_identical_structure_is_not_evidence(self):
        pos = [(rec(0x51, b"ab") + rec(0x52, b"c"), 0), (rec(0x51, b"xy") + rec(0x52, b"d"), 1)]
        task, _ = make_task(pos, [b"zzz"])
        self.assertEqual(m_tlv.mine_tlv(task), [])

    def test_no_positives(self):
        task, _ = make_task([(rec(0x51, b"ab"), 0)], [b"zzz"])
        task.pos = 0
        self.assertEqual(m_tlv.mine_tlv(task), [])


def shifting(sizes):
    """Outer record 0x51 = leaf 0x52 of the given size, then a container 0x53; no offset inside is shared."""
    return [rec(0x51, rec(0x52, bytes([0x40 + n]) * n), rec(0x53, rec(0x61, b"t" * (n + 1)), rec(0x62, b"\x01")))
            for n in sizes]


class StartTest(unittest.TestCase):
    def test_transport_keyed_start(self):
        pos, trs = [], {}
        for u, m in enumerate(shifting((2, 3, 4, 6))):
            trs[len(pos)] = "q"
            pos.append((m, u))
        for u, m in enumerate(shifting((1, 2, 3, 5))):
            trs[len(pos)] = "r"
            pos.append((b"\xee\xee\xee\xee\xee" + m, 10 + u))
        task, U = make_task(pos, [b"zzz"], trs)
        atoms = m_tlv.mine_tlv(task)
        for a, _ in atoms:
            self.assertEqual(task.pos & ~U.mask(a), 0, a)
        a, me = [(a, me) for a, me in atoms if me["kind"] == "tlv" and me["rank"] == 0][0]
        self.assertEqual(me["trk"], 1)
        self.assertEqual(dict(a[1][0][0]), {"q": 0, "r": 5})
        self.assertEqual((me["nv"], me["n1"], me["u"]), (2, 0, 4))
        m = pos[0][0]
        self.assertTrue(core.holds(a, m, "q"))
        self.assertFalse(core.holds(a, m, "r"))
        self.assertTrue(core.holds(a, m, "another"))

    def test_start_set(self):
        pos = [(b"\xee" + m, u) for u, m in enumerate(shifting((2, 3, 4)))]
        pos += [(b"\xee\xee\xee\xee" + m, 5 + u) for u, m in enumerate(shifting((1, 2, 5)))]
        task, U = make_task(pos, [b"zzz"])
        atoms = m_tlv.mine_tlv(task)
        for a, _ in atoms:
            self.assertEqual(task.pos & ~U.mask(a), 0, a)
        a, me = [(a, me) for a, me in atoms if me["kind"] == "tlv" and me["rank"] == 0][0]
        self.assertEqual(a[1][0][0], (1, 4))
        self.assertEqual((me["nv"], me["n1"], me["u"], me["trk"]), (2, 0, 3, 0))
        self.assertFalse(core.holds(a, pos[0][0][1:], "q"))


if __name__ == "__main__":
    unittest.main()
