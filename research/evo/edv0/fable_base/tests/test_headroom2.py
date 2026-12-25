"""HEADROOM-2 census (headroom2.py) on synthetic messages and the synthetic fixture of test_pre1_run only."""
import os
import sys
import unittest
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import test_pre1_run as T1  # noqa: E402
import headroom2 as H  # noqa: E402


def fit(cls, rows, t=1):
    return H.FITTERS[cls]([bytes(r) for r in rows], list(range(len(rows))), [t] * len(rows))


def holds_any(rels, m, t=1):
    return any(r(bytes(m), t) for r in rels)


class ClassTest(unittest.TestCase):
    def test_count_separator_items(self):
        rows = [[0xAA, 3, 1, 0x7C, 2, 0x7C, 3], [0xAA, 2, 5, 0x7C, 6], [0xAA, 4, 1, 0x7C, 1, 0x7C, 1, 0x7C, 9]]
        rels = fit("a_count", rows)
        self.assertTrue(holds_any(rels, [0xAA, 5, 1, 0x7C, 2, 0x7C, 3, 0x7C, 4, 0x7C, 5]))   # unseen 5, 5 items
        self.assertFalse(holds_any(rels, [0xAA, 6, 1, 0x7C, 2, 0x7C, 3, 0x7C, 4, 0x7C, 5]))

    def test_length_field_both_orders(self):
        rows = [[0xAA, n, 0, 0] + [7] * (n - 4) for n in (6, 8, 9)]
        self.assertTrue(holds_any(fit("b_length", rows), [0xAA, 12, 0, 0] + [7] * 8))
        rows = [[0xAA, 0, n] + [7] * (n - 3) for n in (6, 8, 9)]
        rels = fit("b_length", rows, t=2)
        self.assertTrue(holds_any(rels, [0xAA, 0, 11] + [7] * 8, t=2))
        self.assertFalse(holds_any(rels, [0xAA, 0, 12] + [7] * 8, t=2))

    def test_checksum_sum8_target_inside_span(self):
        rows = [[0xAA, 4, 1, 9, 0], [0xAA, 4, 2, 5, 0], [0xAA, 4, 3, 7, 0]]
        for r in rows:
            r[4] = (sum(r[1:4]) + 3) % 256
        rels = fit("c_checksum", rows)                                          # slot 1 is a singleton (4)
        q = [0xAA, 6, 2, 2, 0]
        q[4] = (sum(q[1:4]) + 3) % 256
        self.assertTrue(holds_any(rels, q))
        q[4] = (q[4] + 1) % 256
        self.assertFalse(holds_any(rels, q))

    def test_checksum_crc32_at_end(self):
        def msg(body):
            return list(body) + list((zlib.crc32(bytes(body)) & 0xFFFFFFFF).to_bytes(4, "little"))
        rows = [msg([0xAA, 1, 5, 6]), msg([0xAA, 2, 8, 1]), msg([0xAA, 3, 0, 2])]
        rels = fit("c_checksum", rows)
        self.assertTrue(holds_any(rels, msg([0xAA, 9, 4, 4])))

    def test_bitsplit(self):
        rows = [[0xAA, 0x12], [0xAA, 0x0B]]
        rels = fit("d_bitsplit", rows)
        self.assertTrue(holds_any(rels, [0xAA, 0x0A]))                          # 3-low-bit cut: 0x08|0x02
        self.assertFalse(holds_any(rels, [0xAA, 0xF5]))

    def test_fd_and_copy(self):
        rows = [[0xAA, 3 ^ 9, 3, 9], [0xAA, 5 ^ 1, 5, 1], [0xAA, 6 ^ 6, 6, 6]]
        self.assertTrue(holds_any(fit("e_fd", rows), [0xAA, 7 ^ 2, 7, 2]))
        rows = [[0xAA, v, 0, v] for v in (1, 2, 3)]
        self.assertTrue(holds_any(fit("f_copy", rows), [0xAA, 9, 0, 9]))
        self.assertFalse(holds_any(fit("f_copy", rows), [0xAA, 9, 0, 8]))

    def test_untested_relations_are_not_fitted(self):
        rows = [[0xAA, 4, 1], [0xAA, 4, 1]]                                     # identical rows
        for c in H.FITTED:
            self.assertEqual(H.FITTERS[c]([bytes(r) for r in rows], [0, 1], [1, 1]), [], c)
        rows = [[0xAA, 4, 1], [0xAA, 5, 2]]
        self.assertEqual(H.FITTERS["f_copy"]([bytes(r) for r in rows], [0, 0], [1, 1]), [])   # one unit

    def test_lookup_cannot_output_unseen(self):
        rows = [[0xAA, 1, 5], [0xAA, 2, 6]]
        lk = H.fit_lookup([bytes(r) for r in rows], [0, 1], [1, 1])
        self.assertTrue(lk)
        self.assertFalse(any(r(bytes([0xAA, 3, 5]), 1) for r in lk))


class TlvLenTest(unittest.TestCase):
    def test_tlvL_slot_is_open_when_the_payload_tiles(self):
        a = ("tlvL", ("g",), (0,), frozenset({2}))
        calls = []

        def holds(x, m, tr):
            calls.append(x)
            return x[0] == "tlv"
        rule = [(a,)]
        sc, lk = H.slot_classes(rule, 0, 0, 0, b"\x01\x02", None, [[]], [[]], {}, holds)
        self.assertEqual((sc["real"], sc["strict"], sc["control"], lk), ({"b2_tlvlen"}, {"b2_tlvlen"}, set(), False))
        self.assertEqual(calls, [("tlv", ("g",))])
        fv, fo = H.row_slots((a, ("lmin", 9)), b"\x01", None, lambda x, m, tr: False)
        self.assertEqual((fv, fo), ([0], [1]))


class ControlTest(unittest.TestCase):
    def test_derangement_has_no_fixed_point_and_is_seeded(self):
        for n in range(2, 12):
            d = H.derangement(n, 7)
            self.assertEqual(sorted(d), list(range(n)))
            self.assertTrue(all(d[i] != i for i in range(n)))
            self.assertEqual(d, H.derangement(n, 7))

    def test_control_rows_swap_only_the_target(self):
        T = [("u", b"\xaa\x01\x05", b"\xaa\x09\x06"), ("v", b"\xaa\x02", b"\xaa")]
        out = H.control_rows(T, ("b", 1, frozenset({1})))
        self.assertEqual(out, [("u", b"\xaa\x09\x05")])                         # partner too short: row dropped


class OpenTest(unittest.TestCase):
    def test_open_needs_floor_and_margin_over_control(self):
        base = {n: 0 for n in H.names()}
        lf = dict(base, a_count=20, b_length=8, e_fd=15)
        ctl = dict(base, a_count=12, b_length=0, e_fd=8)
        self.assertEqual(H.opened(lf, ctl), ["a_count", "b_length"])


class CensusTest(T1.Fixture):
    def test_family_census_and_summary(self):
        from core import holds
        H.P._W.update(B=self.B, nested=self.nested)
        F = self.F["syn-a"]
        recs, units, fitted = H.family_census(self.B, self.nested, F, list(self.cfg), holds, "r" * 64)
        self.assertTrue(set(fitted) <= set(H.FITTED))
        for r in recs:
            self.assertTrue(r["reach_strict"] <= r["reach"])
        for r in recs:
            self.assertIn(r["kind"], ("pos", "bang", "other"))
            self.assertTrue(r["reach"] <= set(H.CLASSES))
        npos = sum(len(v) for v in units.values())
        self.assertEqual(npos, bin(self.B.label_mask[F]).count("1"))           # every positive appears once, in its fold
        tok = H.R.tok(F)
        per = {tok: (recs, units, fitted)}
        lf = H.label_free(per)
        self.assertEqual(set(lf), set(H.names()))
        s = H.summarise(per, {tok: "D01"}, H.names())
        for v in s.values():
            self.assertEqual(v["dropped"], v["tp_rows"] < 8 or v["bang_rows"] > v["tp_rows"])
            self.assertLessEqual(v["tp_rows_without_top_family"], v["tp_rows"])

    def test_e4_groups_and_hit(self):
        r_hit = {"kind": "pos", "unit": "u", "reach": {"a_count"}, "pairs": set(), "lookup": False, "closest": "value_only",
                 "mixed_value": set(), "reach_strict": set(), "pairs_strict": set(), "reach_control": set(),
                 "pairs_control": set()}
        r_miss = dict(r_hit, reach=set())
        per = {"t": ([r_hit, r_miss], {"u": [True, r_hit, r_miss], "v": [True, r_hit]}, {})}
        s = H.summarise(per, {"t": "D01"}, ["a_count"])["a_count"]
        self.assertEqual((s["tp_rows"], s["tp_groups_e4"]), (1, 1))             # u has a missed row left; v recovered
        self.assertEqual(s["families"], {"D01": 1})
        per2 = {"t": ([r_hit], {"u": [r_hit]}, {})}
        ctl = dict(r_hit, reach_control={"a_count"})
        s3 = H.summarise({"t": ([ctl] * 9, {"u": [ctl] * 9}, {})}, {"t": "D01"}, ["a_count"])["a_count"]
        self.assertEqual((s3["tp_rows"], s3["control"]["tp_rows"], s3["dropped"]), (9, 9, True))   # real must beat control
        self.assertEqual(H.summarise(per2, {"t": "D13"}, ["a_count"])["a_count"]["families"], {"D04+D13+D14": 1})

    def test_training_rows_only(self):
        """fit_slot sees only the training rows it is given (never a test-fold row)."""
        seen = []
        orig = H.FITTERS["f_copy"]
        H.FITTERS["f_copy"] = lambda rows, units, t_of: seen.append(list(rows)) or []
        try:
            H.P._W.update(B=self.B, nested=self.nested)
            from core import holds
            F = self.F["syn-b"]
            H.family_census(self.B, self.nested, F, list(self.cfg), holds)
        finally:
            H.FITTERS["f_copy"] = orig
        train_msgs = set()
        for rule, pos, idx, test, train in H.P.outer(self.B, self.nested, F, list(self.cfg)):
            train_msgs |= {self.B.U.msgs[i] for i in idx}
        real = [r for rows in seen for r in rows]
        self.assertTrue(real)
        # real fits see training rows only; control fits differ from a training row in the target byte only
        for r in real:
            self.assertTrue(r in train_msgs or any(len(r) == len(t) and sum(x != y for x, y in zip(r, t)) <= 1
                                                   for t in train_msgs))

    def test_refusals(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x")
            open(p, "w").close()
            with self.assertRaises(SystemExit):
                H.main(["run", "--fable-dev", T1.FABLE_DEV, "--design-traffic", p, "--b0-result", p, "--rule", p,
                        "--out", os.path.join(d, "o")])


if __name__ == "__main__":
    unittest.main()
