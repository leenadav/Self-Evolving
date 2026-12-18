#!/usr/bin/env python3
"""Tests of m_text on SYNTHETIC payloads (invented syntaxes, no real traffic and no real protocol)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import core  # noqa: E402
import m_text  # noqa: E402


class FakeTask:
    def __init__(self, rows, npos, units=None):
        """rows: list of payloads; the first npos rows are the training positives (one unit each unless given)."""
        self.U = core.Universe([{"msg": m, "transport": "x"} for m in rows])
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


# An invented nested syntax: groups are <...>, quoted tokens |...| (with ^ as escape), "=" follows a key, "~" separates.
NEST = [
    b"<|zeta|=<|qq|=7>~|omega|=<>>",
    b"<|zeta|=<>~|omega|=<|rr|=12~|ss|=<>>>",
    b"<|omega|=<|qq|=305>>",
    b"<|zeta|=<|we<ird|=1>~|omega|=<>>",
    b"<|zeta|=<|a^|b|=44>>",
    b"<|omega|=<>~|zeta|=<|qq|=9~|rr|=<|ss|=0>>>",
    b"<|zeta|=<|qq|=|>>>>|>~|omega|=<>>",
]
NEST_BAD = [
    b"<|zeta|=<|qq|=7>~|omega|=<>",       # a group is left open
    b"<|zeta|=<|qq|=7>~|omega|=<>>>",     # one closer too many
    b"<|zeta|=<|qq|=7>~|omega=<>>",       # a quote is left open
    b"<|zeta|=<|qq|=7>>junk",             # bytes after the group
    b"<|zeta|=<|qq|=7>>\x01",             # a control byte
]


def chain_xor(p, key):
    out = bytearray()
    prev = key
    for b in p:
        prev = b ^ prev
        out.append(prev)
    return bytes(out)


def chain_add(p, key):
    out = bytearray()
    prev = key
    for b in p:
        prev = (b + prev) & 255
        out.append(prev)
    return bytes(out)


def const_xor(p, c):
    return bytes(b ^ c for b in p)


def atoms_of(task, fn=None):
    return (fn or m_text.mine_text_all)(task)


def by_kind(atoms, kind):
    return [(a, m) for a, m in atoms if a[0] == kind]


class Base(unittest.TestCase):
    def check_invariants(self, task, atoms):
        self.assertEqual(len({a for a, _ in atoms}), len(atoms))
        for a, meta in atoms:
            hash(a)
            for key in ("kind", "u", "nu", "sub"):
                self.assertIn(key, meta)
            self.assertEqual(meta["kind"], a[0])
            self.assertLessEqual(meta["u"], meta["nu"])
            for i in core.bits(task.pos):
                self.assertTrue(core.holds(a, task.U.msgs[i], task.U.trs[i]), (a[0], task.U.msgs[i]))

    def rejected(self, atoms, msg):
        return [a[0] for a, _ in atoms if not core.holds(a, msg, "x")]


class TestViews(Base):
    def test_chain_views_match_a_plain_loop(self):
        for seed in range(1, 6):
            m = noise(seed, 3 + 7 * seed)
            for key in (0, 5, 200):
                self.assertEqual(m_text.view(("xp", key), chain_xor(m, key)), m)
                self.assertEqual(m_text.view(("df", key), chain_add(m, key)), m)
                self.assertEqual(m_text.view(("xp", -1), chain_xor(m, key)), m[1:])
                self.assertEqual(m_text.view(("df", -1), chain_add(m, key)), m[1:])
            self.assertEqual(m_text.view(("xc", 77), const_xor(m, 77)), m)
            self.assertEqual(m_text.view(("id", 0), m), m)
        self.assertEqual(m_text.view(("xp", 3), b""), b"")
        self.assertEqual(m_text.view(("df", -1), b"\x09"), b"")

    def test_binary_payloads_give_nothing(self):
        rows = [noise(s, 20 + s) for s in range(1, 9)]
        self.assertEqual(m_text.mine_text_all(FakeTask(rows, 8)), [])
        self.assertEqual(m_text.mine_text(FakeTask(rows, 8)), [])

    def test_sparse_binary_is_not_mistaken_for_xored_text(self):
        rows = [bytes([3, 0, 0, s, 0, 0, 0, 1 + s, 0, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0, s]) for s in range(1, 8)]
        self.assertIsNone(m_text.choose_view(rows, list(range(len(rows)))))
        self.assertEqual(m_text.mine_text_all(FakeTask(rows, 7)), [])

    def test_identity_view_for_plain_text(self):
        v, info = m_text.choose_view(NEST, list(range(len(NEST))))
        self.assertEqual(v, ("id", 0))

    def test_chained_xor_view_and_key(self):
        key = 0xB7
        rows = [chain_xor(p, key) for p in NEST] + [chain_xor(p, key) for p in NEST_BAD]
        task = FakeTask(rows, len(NEST))
        v, info = m_text.choose_view(rows[:len(NEST)], list(range(len(NEST))))
        self.assertEqual(v, ("xp", key))          # the key is fitted: the first byte must open the outer group
        atoms = atoms_of(task)
        self.check_invariants(task, atoms)
        self.assertTrue(all(a[1] == v for a, _ in atoms))
        for bad in rows[len(NEST):]:
            self.assertTrue(self.rejected(m_text.mine_text(task), bad), bad)

    def test_chained_xor_with_a_seven_bit_key(self):
        rows = [chain_xor(p, 0x15) for p in NEST]
        v, info = m_text.choose_view(rows, list(range(len(rows))))
        self.assertEqual(v, ("xp", 0x15))

    def test_chained_difference_view(self):
        key = 0x90
        rows = [chain_add(p, key) for p in NEST] + [chain_add(p, key) for p in NEST_BAD]
        task = FakeTask(rows, len(NEST))
        v, info = m_text.choose_view(rows[:len(NEST)], list(range(len(NEST))))
        self.assertEqual(v, ("df", key))
        atoms = atoms_of(task)
        self.check_invariants(task, atoms)
        for bad in rows[len(NEST):]:
            self.assertTrue(self.rejected(m_text.mine_text(task), bad), bad)

    def test_chained_view_without_a_determined_key_drops_the_first_byte(self):
        texts = [b"%cplain words number %d and so on" % (65 + i, i * 37) for i in range(6)]
        rows = [chain_xor(p, 0xC0 + i) for i, p in enumerate(texts)]
        v, info = m_text.choose_view(rows, list(range(len(rows))))
        self.assertEqual(v, ("xp", -1))
        task = FakeTask(rows, len(rows))
        self.check_invariants(task, atoms_of(task))

    def test_constant_xor_and_inversion(self):
        for c in (0x9C, 0xFF):
            rows = [const_xor(p, c) for p in NEST] + [const_xor(p, c) for p in NEST_BAD]
            task = FakeTask(rows, len(NEST))
            v, info = m_text.choose_view(rows[:len(NEST)], list(range(len(NEST))))
            self.assertEqual(v, ("xc", c))
            for m in rows[:len(NEST)]:
                self.assertEqual(m_text._nonprint(m_text.view(v, m)), 0)
            atoms = atoms_of(task)
            self.check_invariants(task, atoms)
            self.assertTrue(by_kind(atoms, "t.bal"))
            for bad in rows[len(NEST):]:
                self.assertTrue(self.rejected(m_text.mine_text(task), bad), bad)

    def test_two_units_are_not_enough_for_a_transform(self):
        rows = [const_xor(p, 0x9C) for p in NEST[:2]]
        self.assertIsNone(m_text.choose_view(rows, [0, 1]))


class TestBrackets(Base):
    def setUp(self):
        self.task = FakeTask(NEST + NEST_BAD, len(NEST))
        self.atoms = atoms_of(self.task)

    def test_configuration_is_discovered(self):
        cfg = m_text.discover(NEST, list(range(len(NEST))))
        self.assertEqual(cfg, (b"<>", ord("|"), ord("^")))

    def test_invariants_and_rejections(self):
        self.check_invariants(self.task, self.atoms)
        bal = by_kind(self.atoms, "t.bal")
        self.assertEqual(len(bal), 1)
        self.assertEqual(bal[0][1]["u"], len(NEST))
        self.assertGreaterEqual(bal[0][1]["depth"], 2)
        self.assertEqual(self.rejected(bal, NEST_BAD[0]), ["t.bal"])
        self.assertEqual(self.rejected(bal, NEST_BAD[1]), ["t.bal"])
        self.assertEqual(self.rejected(bal, NEST_BAD[2]), ["t.bal"])
        self.assertIn("t.top", self.rejected(self.atoms, NEST_BAD[3]))
        self.assertIn("t.out", self.rejected(self.atoms, NEST_BAD[3]))
        self.assertIn("t.pmin", self.rejected(self.atoms, NEST_BAD[4]))
        self.assertIn("t.cls", self.rejected(self.atoms, NEST_BAD[4]))

    def test_structure_values(self):
        cfg = (b"<>", ord("|"), ord("^"))
        self.assertEqual(m_text.struct(b"<|a|=<>>", cfg), (2, 1, frozenset()))
        self.assertEqual(m_text.struct(b"<><<>> x", cfg), (2, 2, frozenset(b" x")))
        self.assertIsNone(m_text.struct(b"<<>", cfg))
        self.assertIsNone(m_text.struct(b"><", cfg))
        self.assertIsNone(m_text.struct(b"<|>", cfg))
        self.assertEqual(m_text.struct(b"|<<<|", cfg), (0, 0, frozenset({256})))
        self.assertEqual(m_text.struct(b"", cfg), (0, 0, frozenset()))
        two = (b"<>()", -1, -1)
        self.assertEqual(m_text.struct(b"<(<>)()>", two)[:2], (3, 1))
        self.assertIsNone(m_text.struct(b"<(>)", two))

    def test_keys_by_depth_with_unit_statistics(self):
        keys = {a[4]: (a, m) for a, m in by_kind(self.atoms, "t.keys")}
        self.assertEqual(keys[1][0][3], ord("="))
        self.assertEqual(keys[1][0][5], frozenset({"zeta", "omega"}))
        self.assertEqual((keys[1][1]["nv"], keys[1][1]["n1"]), (2, 0))
        self.assertIn("qq", keys[2][0][5])
        self.assertGreater(keys[2][1]["n1"], 0)        # some inner keys were seen in one unit only
        other = b"<|zeta|=<|qq|=7>~|other|=<>>"
        self.assertEqual(self.rejected([keys[1]], other), ["t.keys"])
        self.assertEqual(self.rejected([keys[1]], b"<|zeta|=<|never|=7>>"), [])

    def test_skeleton_alphabet_ignores_quoted_text(self):
        up = by_kind(self.atoms, "t.upunct")[0]
        self.assertEqual(up[0][3], frozenset(b"<>=~"))
        self.assertEqual(self.rejected([up], b"<|zeta|=<|q;q|=7>>"), [])
        self.assertEqual(self.rejected([up], b"<|zeta|=<|qq|=7;>>"), ["t.upunct"])

    def test_core_tier_is_a_subset(self):
        core_atoms = m_text.mine_text(self.task)
        self.assertTrue(core_atoms)
        self.assertTrue({a for a, _ in core_atoms} <= {a for a, _ in self.atoms})
        self.assertNotIn("t.bigram", {a[0] for a, _ in core_atoms})
        self.assertLessEqual(len(self.atoms), m_text.MAX_ATOMS)

    def test_deterministic(self):
        again = atoms_of(FakeTask(NEST + NEST_BAD, len(NEST)))
        self.assertEqual([a for a, _ in again], [a for a, _ in self.atoms])
        self.assertEqual([m for _, m in again], [m for _, m in self.atoms])


class TestTokens(Base):
    # An invented line syntax: a word, a blank, numbers joined by ";", closed by "!" and a line feed.
    LINES = [b"Zap 12;7!\n", b"zap 3;99;4!\n", b"ZAP 1!\n", b"mux 40;41!\n", b"Mux 5;6;7;8!\n", b"mux 77!\n"]

    def setUp(self):
        self.task = FakeTask(self.LINES + [b"zap 12;7!\n extra!\n", b"qqq 1!\n", b"zap 12;7", b"z4p 1!\n"],
                             len(self.LINES), units=[0, 1, 2, 3, 4, 5, 6, 7, 8, 9])
        self.atoms = atoms_of(self.task)

    def test_invariants(self):
        self.check_invariants(self.task, self.atoms)

    def test_terminator_and_its_count(self):
        end = by_kind(self.atoms, "t.end")[0]
        self.assertEqual(end[0][2], b"!\n")
        tc = by_kind(self.atoms, "t.tcnt")[0]
        self.assertEqual(tc[0][3], frozenset({1}))
        self.assertEqual(self.rejected([tc], b"zap 12;7!\n extra!\n"), ["t.tcnt"])
        self.assertEqual(self.rejected([end], b"zap 12;7"), ["t.end"])

    def test_first_token_vocabulary_case_folding_and_shape(self):
        sp = [(a, m) for a, m in by_kind(self.atoms, "t.tok1") if a[2] == b" "]
        exact = [x for x in sp if x[0][3] == 0][0]
        fold = [x for x in sp if x[0][3] == 1][0]
        self.assertEqual(exact[1]["n1"], exact[1]["nv"] - 1)   # only one spelling was seen in two units
        self.assertEqual(fold[0][4], frozenset({b"zap", b"mux"}))
        self.assertEqual((fold[1]["nv"], fold[1]["n1"]), (2, 0))
        self.assertEqual(self.rejected([fold], b"zAP 1!\n"), [])
        self.assertEqual(self.rejected([fold], b"qqq 1!\n"), ["t.tok1"])
        self.assertEqual(self.rejected([fold], b"no-blank-here"), [])            # vacuous without the delimiter
        shp = [(a, m) for a, m in by_kind(self.atoms, "t.shp1") if a[2] == b" "][0]
        self.assertEqual(shp[0][3], frozenset({b"a"}))
        self.assertEqual(self.rejected([shp], b"z4p 1!\n"), ["t.shp1"])

    def test_delimiter_counts(self):
        cm = {a[2]: (a, m) for a, m in by_kind(self.atoms, "t.cmin")}
        self.assertEqual(cm[b" "][0][3], 1)
        self.assertEqual(self.rejected([cm[b"!"]], b"zap 12;7\n"), ["t.cmin"])

    def test_same_unit_rows_count_once(self):
        rows = self.LINES + [self.LINES[0]]
        task = FakeTask(rows, len(rows), units=[0, 1, 2, 3, 4, 5, 0])
        for a, meta in atoms_of(task):
            self.assertEqual(meta["nu"], 6)
            self.assertLessEqual(meta["u"], 6)


class TestRobustness(Base):
    EDGE = [b"", b"\x00", b"q", b"\xff", b"<", b"|", b"^", b"^^", b"<" * 400, b"<>" * 300, bytes(range(256))]

    def test_evaluation_never_raises_on_edge_payloads(self):
        for rows in (NEST, [chain_xor(p, 0x31) for p in NEST], [chain_add(p, 0x31) for p in NEST],
                     [const_xor(p, 0xA5) for p in NEST], TestTokens.LINES):
            task = FakeTask(rows + self.EDGE, len(rows))
            atoms = atoms_of(task)
            self.assertTrue(atoms)
            for a, _ in atoms:
                self.assertIn(a[0], core.EXTRA)
                for m in self.EDGE:
                    self.assertIn(core.holds(a, m, "x"), (True, False))

    def test_positives_with_empty_or_one_byte_payloads(self):
        for rows in ([b"", b"ab cd\n", b"ef gh\n"], [b"a", b"b", b"c"], [b""], [b"\x00"]):
            task = FakeTask(rows, len(rows))
            self.check_invariants(task, atoms_of(task))

    def test_nesting_beyond_the_cap_is_unbalanced_and_gives_no_bracket_atoms(self):
        cap = m_text.DEPTH_CAP
        cfg = (b"<>", -1, -1)
        self.assertEqual(m_text.struct(b"<" * cap + b">" * cap, cfg), (cap, 1, frozenset()))
        self.assertIsNone(m_text.struct(b"<" * (cap + 1) + b">" * (cap + 1), cfg))
        rows = [b"<" * (cap + 1 + i) + b"ab" + b">" * (cap + 1 + i) for i in range(4)]
        task = FakeTask(rows, len(rows))
        atoms = atoms_of(task)
        self.check_invariants(task, atoms)
        self.assertFalse(by_kind(atoms, "t.bal"))

    def test_empty_outside_set_is_stratified_as_an_absence(self):
        out = by_kind(atoms_of(FakeTask(NEST, len(NEST))), "t.out")[0]
        self.assertEqual(out[0][3], frozenset())
        self.assertTrue(out[1]["sub"].endswith(".e"))
        self.assertEqual((out[1]["nv"], out[1]["u"]), (0, len(NEST)))

    def test_constant_xor_search_agrees_with_a_direct_scan(self):
        rows = [const_xor(p, 0x9C) for p in NEST]
        good = [c for c in range(1, 256) if all(m_text._nonprint(const_xor(m, c)) == 0 for m in rows)]
        v, info = m_text.choose_view(rows, list(range(len(rows))))
        self.assertIn(v[1], good)
        self.assertIn(0x9C, good)


class TestHead(Base):
    def test_printable_head_before_binary(self):
        rows = [b"KXQZ" + bytes([65 + s]) + noise(s, 12 + s) for s in range(1, 7)] + [b"KX\x02Z" + noise(9, 9)]
        task = FakeTask(rows, 6)
        atoms = atoms_of(task)
        self.check_invariants(task, atoms)
        self.assertEqual({a[0] for a, _ in atoms}, {"t.plen", "t.bc"})
        plen = by_kind(atoms, "t.plen")[0]
        self.assertGreaterEqual(plen[0][2], 5)
        self.assertEqual(self.rejected([plen], rows[-1]), ["t.plen"])
        self.assertIn("t.bc", self.rejected(atoms, rows[-1]))


if __name__ == "__main__":
    unittest.main()
