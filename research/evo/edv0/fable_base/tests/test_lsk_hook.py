"""LSK-1 hook (lsk_hook.py) and driver guards (lsk_run.py). No traffic file and no vocabulary file needed."""
import contextlib
import io
import json
import os
import random
import sys
import tempfile
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "..", "fable_dev"))
import core  # noqa: E402
import m_text  # noqa: E402
import lsk_hook as H  # noqa: E402
import lsk_run as R  # noqa: E402
import lsk_validate as LV  # noqa: E402

H.register(core, m_text)
SRC = {"field": "f", "source_url": "https://example.invalid/spec", "source_section": "1.1", "source_class": "SPEC"}
HDR = {"schema": H.SCHEMA, "sources": "s" * 64, "date": "2026-12-22"}


def holds_all(conj, m):
    return all(core.holds(a, m) for a in conj)


def item(**kw):
    d = dict(SRC)
    d.update(kw)
    return d


def pos_of(msgs, units=None):
    return [(units[i] if units else i, m) for i, m in enumerate(msgs)]


class G1G2Test(unittest.TestCase):
    def test_g1_locks_closed_slots_only(self):
        pos = pos_of([b"\x01\x05", b"\x01\x06", b"\x01\x05", b"\x01\x06"], units=[0, 1, 2, 3])
        conj, st = H.transform((), pos, g=True, g_skip=("G2", "G3", "G4"))
        self.assertEqual(st["G1_locks"], 2)
        self.assertIn(("lsk", ("G1",), ("b", 0, frozenset({1}))), conj)
        one_group = pos_of([b"\x01", b"\x01"], units=[0, 0])
        self.assertEqual(H.transform((), one_group, g=True, g_skip=("G2", "G3", "G4"))[0], ())

    def test_g2_hulls_tags_and_bytes_not_lengths(self):
        tag = ("tlvT", 0, 1, frozenset({b"\x01", b"\x04"}))
        ln = ("tlvL", 0, 1, frozenset({1, 9}))
        conj, _ = H.transform((tag, ln), [], g=True, g_skip=("G1", "G3", "G4"))
        self.assertEqual(conj[0], ("lsk", ("G2",), ("tlvT", 0, 1, frozenset(bytes([x]) for x in range(1, 5)))))
        self.assertEqual(conj[1], ln)


class G3Test(unittest.TestCase):
    def test_token_shape_and_case_fold(self):
        a = ("t.tok1", H.RAW_VIEW, b" ", 0, frozenset({b"GET", b"POST"}))
        conj, _ = H.transform((a,), [], g=True, g_skip=("G1", "G2", "G4"))
        self.assertEqual(conj[0][1], ("G3",))
        for m, want in ((b"GET x", True), (b"get x", True), (b"PUT x", True), (b"DELETE x", False), (b"G3T x", False)):
            self.assertEqual(holds_all(conj, m), want, m)
        self.assertFalse(core.holds(a, b"PUT x"))


class G4Test(unittest.TestCase):
    def test_int16_needs_both_bytes_observed(self):
        msgs = [bytes([0, v]) for v in (10, 20, 30)]                    # byte 2 never observed
        conj = (("b", 1, frozenset({10, 20, 30})),)
        out, st = H.transform(conj, pos_of(msgs, units=[0, 1, 2]), g=True, g_skip=("G1",))
        self.assertNotIn("G4_int16", st)

    def test_int16_flag_free_and_closed_slots_excluded(self):
        msgs = [bytes([0, 10, 1, 50, 7]), bytes([0, 20, 2, 60, 8]), bytes([0, 30, 4, 70, 9])]
        pos = pos_of(msgs)
        conj = tuple(("b", j, frozenset(m[j] for m in msgs)) for j in range(5))
        out, st = H.transform(conj, pos, g=True, g_skip=("G1", "G2", "G3"))
        self.assertEqual(st.get("G4_int16"), 1)
        self.assertIn(("lsk", ("G4",), ("lsk.u", 0, 2, "big", ((10, 30),))), out)
        self.assertIn(("lsk", ("G4",), ("lsk.flag", 2, 7)), out)
        self.assertIn(("lsk", ("G4",), ("lsk.flag", 4, 15)), out)
        self.assertEqual(st.get("G4_free"), 1)
        self.assertFalse(any(a[0] == "b" and a[1] == 3 for a in out))
        self.assertTrue(holds_all(out, bytes([0, 25, 3, 9, 7])))
        self.assertFalse(holds_all(out, bytes([0, 31, 3, 9, 7])))
        self.assertFalse(holds_all(out, bytes([0, 25, 8, 9, 7])))
        locked, _ = H.transform(conj, pos, g=True, g_skip=("G2", "G3"))
        self.assertNotIn("G4_int16", H.transform(conj, pos, g=True, g_skip=("G2", "G3"))[1])
        self.assertTrue(any(a[0] == "lsk" and a[1] == ("G1",) for a in locked))


class VTest(unittest.TestCase):
    POS = pos_of([b"\x01\x05zz", b"\x01\x06zz"])

    def test_widen_binary(self):
        conj = (("b", 1, frozenset({5, 6})), ("bm", 0, 0xF0, 0x00))
        out, st = H.transform(conj, self.POS, v_items=[item(item_id="a", kind="binary", offset=1, width=1,
                                                           byte_order="be", values=[7]),
                                                      item(item_id="b", kind="binary", offset=0, width=1,
                                                           byte_order="be", ranges=[[16, 17]]),
                                                      item(item_id="c", kind="binary", offset=3, width=1,
                                                           byte_order="be", values=[1])], v_mode="widen")
        self.assertEqual(out[0], ("lsk", ("V:a",), ("b", 1, frozenset({5, 6, 7}))))
        self.assertTrue(holds_all(out, b"\x11\x07"))
        self.assertEqual((st["V_proposed"], st["V_matched"], st["V_no_coverage"]), (3, 2, 1))
        opened, _ = H.transform(conj, self.POS, v_items=[item(item_id="o", kind="binary", offset=1, width=1,
                                                              byte_order="be", open=True)], v_mode="widen")
        self.assertEqual(opened, conj[1:])

    def test_width2_matches_only_an_exact_int_atom(self):
        it = item(item_id="w", kind="binary", offset=0, width=2, byte_order="be", values=[300])
        u16 = ("lsk.u", 0, 2, "big", ((10, 30),))
        out, st = H.transform((u16,), [], v_items=[it], v_mode="widen")
        self.assertEqual(out[0], ("lsk", ("V:w",), ("lsk.u", 0, 2, "big", ((10, 30), (300, 300)))))
        le = dict(it, byte_order="le")
        self.assertEqual(H.transform((u16,), [], v_items=[le], v_mode="widen")[1]["V_no_coverage"], 1)
        self.assertEqual(H.transform((("b", 0, frozenset({1})),), [], v_items=[it], v_mode="widen")[1]["V_no_coverage"], 1)

    def test_closed_adds_atoms_and_counts_conflicts(self):
        it = item(item_id="c", kind="binary", offset=2, width=1, byte_order="be", values=[0x61])
        out, st = H.transform((), self.POS, v_items=[it], v_mode="closed")
        self.assertEqual(out, (("lsk", ("V:c",), ("b", 2, frozenset({0x61, ord("z")}))),))
        self.assertEqual(st["V_conflict_values"], 1)
        tok = item(item_id="t", kind="text", token_position=1, case_sensitive=False, keywords=["HTTP/1.1"])
        pos = pos_of([b"GET HTTP/1.0\r\n"])
        out, _ = H.transform((), pos, v_items=[tok], v_mode="closed")
        self.assertTrue(holds_all(out, b"GET http/1.1\r\n"))
        self.assertFalse(holds_all(out, b"GET HTTP/2\r\n"))
        self.assertEqual(H.transform((), pos, v_items=[tok], v_mode="widen")[0], ())

    def test_text_token0_and_header(self):
        a = ("t.tok1", H.RAW_VIEW, b" ", 0, frozenset({b"GET"}))
        kw = item(item_id="k", kind="text", token_position=0, case_sensitive=False, keywords=["put"])
        out, _ = H.transform((a,), [], v_items=[kw], v_mode="widen")
        self.assertTrue(holds_all(out, b"PUT /"))
        other_delim = ("t.tok1", H.RAW_VIEW, b"/", 0, frozenset({b"GET"}))
        self.assertEqual(H.transform((other_delim,), [], v_items=[kw], v_mode="widen")[1]["V_no_coverage"], 1)
        uw = ("t.uword", H.RAW_VIEW, ((), -1, -1), frozenset({"Host"}))
        hd = item(item_id="h", kind="text", header_name="Accept", case_sensitive=False, open=None)
        hd.pop("open")
        hd["keywords"] = ["x"]
        out, st = H.transform((uw,), [], v_items=[hd], v_mode="widen")
        self.assertEqual(st["V_matched"], 1)
        self.assertEqual(out[0][2][0], "lsk.tok")
        self.assertIn("accept", out[0][2][4])                           # folded set
        self.assertTrue(holds_all(out, b"ACCEPT Host"))
        self.assertTrue(holds_all(out, b"aCcEpT"))
        self.assertFalse(holds_all(out, b"Other"))

    def test_width4_is_no_coverage_and_width1_ranges_equal_values(self):
        u32 = ("lsk.u", 0, 4, "big", ((1, 9),))
        w4 = item(item_id="w4", kind="binary", offset=0, width=4, byte_order="be", values=[5])
        for mode in ("widen", "closed"):
            out, st = H.transform((u32,), self.POS, v_items=[w4], v_mode=mode)
            self.assertEqual((out, st["V_no_coverage"], st.get("V_added", 0)), ((u32,), 1, 0))
            out, st = H.transform((), self.POS, v_items=[w4], v_mode=mode)
            self.assertEqual((out, st["V_no_coverage"]), ((), 1))
        rng = random.Random(3)
        for mode in ("widen", "closed"):
            for conj in ((("b", 1, frozenset({5, 6})),), ()):
                by_r, _ = H.transform(conj, self.POS, v_items=[item(item_id="r", kind="binary", offset=1, width=1,
                                                                    byte_order="be", ranges=[[7, 9], [200, 201]])],
                                      v_mode=mode)
                by_v, _ = H.transform(conj, self.POS, v_items=[item(item_id="r", kind="binary", offset=1, width=1,
                                                                    byte_order="be", values=[7, 8, 9, 200, 201])],
                                      v_mode=mode)
                for _ in range(300):
                    m = bytes(rng.randrange(256) for _ in range(rng.randint(0, 3)))
                    self.assertEqual(holds_all(by_r, m), holds_all(by_v, m))

    def test_closed_token0_adds_tok1_and_header_never_adds(self):
        pos = pos_of([b"GET / HTTP/1.1\r\n", b"HEAD / HTTP/1.1\r\n"])
        kw = item(item_id="k", kind="text", token_position=0, case_sensitive=False, keywords=["PUT"])
        out, st = H.transform((), pos, v_items=[kw], v_mode="closed")
        self.assertEqual(out, (("lsk", ("V:k",), ("t.tok1", H.RAW_VIEW, b" ", 1, frozenset({b"put", b"get", b"head"}))),))
        self.assertEqual(st["V_conflict_values"], 2)
        self.assertTrue(holds_all(out, b"put /x"))
        self.assertFalse(holds_all(out, b"POST /x"))
        self.assertEqual(H.transform((), pos, v_items=[kw], v_mode="widen")[0], ())
        hd = item(item_id="h", kind="text", header_name="Accept", case_sensitive=False, keywords=["x"])
        hopen = item(item_id="o", kind="text", header_name="Accept", case_sensitive=False, open=True)
        for mode in ("widen", "closed"):
            self.assertEqual(H.transform((), pos, v_items=[hd, hopen], v_mode=mode)[0], ())

    def test_post_build_order_on_random_rules_and_rows(self):
        """RULE §3.3: on every row set, WIDEN accepts a superset of the base rule's rows (fable-b0, or G for the G+V
        arms), CLOSED accepts a subset of WIDEN's, and CLOSED keeps every training positive."""
        rng = random.Random(7)
        words = [b"GET", b"get", b"PUT", b"HEAD", b"X1"]

        def msg():
            if rng.random() < 0.4:
                return rng.choice(words) + b" " + rng.choice(words) + b" /p\r\nAccept: x\r\n"
            return bytes(rng.randrange(256) for _ in range(rng.randint(0, 8)))

        def rand_item(i):
            kind = rng.choice(("binary", "binary", "text"))
            if kind == "binary":
                it = item(item_id=str(i), kind="binary", offset=rng.randrange(6), width=rng.choice((1, 1, 2, 4)),
                          byte_order=rng.choice(("be", "le")))
                c = rng.randrange(3)
                if c == 0:
                    it["values"] = [rng.randrange(256) for _ in range(2)]
                elif c == 1:
                    lo = rng.randrange(250)
                    it["ranges"] = [[lo, lo + rng.randrange(6)]]
                else:
                    it["open"] = True
                return it
            it = item(item_id=str(i), kind="text", case_sensitive=rng.random() < 0.5)
            if rng.random() < 0.7:
                it["token_position"] = rng.choice((0, 0, 1, 2))
            else:
                it["header_name"] = rng.choice(("Accept", "Host"))
            if rng.random() < 0.8:
                it["keywords"] = [rng.choice(words).decode()]
            else:
                it["open"] = True
            return it

        for _ in range(300):
            msgs = [msg() for _ in range(4)]
            pos = pos_of(msgs, units=[0, 1, 2, 3])
            conj = tuple(("b", j, frozenset(m[j] for m in msgs if len(m) > j)) for j in range(3)
                         if rng.random() < 0.7)
            if rng.random() < 0.5:
                conj += (("t.tok1", H.RAW_VIEW, b" ", rng.randrange(2),
                          frozenset(m.split(b" ")[0] for m in msgs if b" " in m)),)
            items = [rand_item(i) for i in range(4)]
            rows = msgs + [msg() for _ in range(30)]
            for g in (False, True):
                base, _ = H.transform(conj, pos, g=g)
                wid, _ = H.transform(conj, pos, g=g, v_items=items, v_mode="widen")
                clo, _ = H.transform(conj, pos, g=g, v_items=items, v_mode="closed")
                for m in rows:
                    if holds_all(base, m):
                        self.assertTrue(holds_all(wid, m), (conj, items, m))
                    if holds_all(clo, m):
                        self.assertTrue(holds_all(wid, m), (conj, items, m))
                for m in msgs:
                    if holds_all(base, m):
                        self.assertTrue(holds_all(clo, m), (conj, items, m))

    def test_g3_never_hides_a_supplied_keyword(self):
        """KH/CF finding on f1ce23ce: with G, a widened t.tok1 / t.uword keyword outside the observed character classes
        must still be accepted."""
        tok1 = ("t.tok1", H.RAW_VIEW, b" ", 0, frozenset({b"GET"}))
        kw = item(item_id="k", kind="text", token_position=0, case_sensitive=True, keywords=["M-SEARCH"])
        pos = pos_of([b"GET /a", b"GET /b"])
        for g in (False, True):
            out, _ = H.transform((tok1,), pos, g=g, g_skip=("G1",), v_items=[kw], v_mode="widen")   # G1 would lock bytes
            self.assertTrue(holds_all(out, b"M-SEARCH /q"), g)
            self.assertFalse(holds_all(out, b"m-search /q"), g)          # case-sensitive item
            self.assertEqual(holds_all(out, b"PUT /q"), g)               # G3 shape accepts PUT, base does not
        uw = ("t.uword", H.RAW_VIEW, ((), -1, -1), frozenset({"Host"}))
        hd = item(item_id="h", kind="text", header_name="Xy", case_sensitive=True, keywords=["ignored"])
        for g in (False, True):
            out, _ = H.transform((uw,), [], g=g, g_skip=("G1",), v_items=[hd], v_mode="widen")
            self.assertTrue(holds_all(out, b"Xy Host"), g)
            self.assertFalse(holds_all(out, b"ignored"), g)
        out, _ = H.transform((uw,), pos_of([b"Host"]), g=True, g_skip=("G1",))
        self.assertTrue(holds_all(out, b"Abcd"))                         # G3 alone: shape rule (Ul, length 4)

    def test_true_ascii_fold(self):
        self.assertEqual(H.afold("GeT-É"), "get-É")
        self.assertEqual(H.afold(b"GeT\xc9"), b"get\xc9")
        tok1 = ("t.tok1", H.RAW_VIEW, b" ", 0, frozenset({b"GET"}))
        kw = item(item_id="k", kind="text", token_position=0, case_sensitive=False, keywords=["notify"])
        out, _ = H.transform((tok1,), [], v_items=[kw], v_mode="widen")
        for m in (b"NOTIFY *", b"NoTiFy *", b"notify *"):
            self.assertTrue(holds_all(out, m))
        self.assertFalse(holds_all(out, b"get *"))                        # the base atom keeps its own case rule

    def test_closed_adds_nothing_where_a_slot_atom_touches_the_bytes(self):
        u16 = ("lsk.u", 0, 2, "big", ((1, 9),))
        for it in (item(item_id="a", kind="binary", offset=1, width=1, byte_order="be", values=[3]),
                   item(item_id="b", kind="binary", offset=1, width=2, byte_order="be", values=[3])):
            out, st = H.transform((u16,), self.POS, v_items=[it], v_mode="closed")
            self.assertEqual((out, st["V_no_coverage"]), ((u16,), 1))
        w2 = item(item_id="w", kind="binary", offset=0, width=2, byte_order="be", values=[3])
        for atom in (("bm", 1, 0xF0, 0), ("lsk.flag", 1, 0x0F), ("lsk.anyof", ("b", 1, frozenset({5})), 1, frozenset()),
                     ("lsk.u", 0, 2, "little", ((1, 9),)), ("b", 0, frozenset({1}))):   # start-relative: block
            out, st = H.transform((atom,), self.POS, v_items=[w2], v_mode="closed")
            self.assertEqual((out, st.get("V_added", 0)), ((atom,), 0), atom)
        w1 = item(item_id="a", kind="binary", offset=1, width=1, byte_order="be", values=[3])
        kifs = (("kif", ("kb", 1, 7), ("lset", frozenset({4}))), ("kif", ("kbit", 1, 1, 1), ("lset", frozenset({4}))),
                ("kif", ("kb", 3, 7), ("b", 1, frozenset({6}))), ("kif", ("ktr", "udp"), ("b", 1, frozenset({6}))))
        for atom in kifs:                                                # kif blocks at its fixed-offset bytes (rev 1.8)
            out, st = H.transform((atom,), self.POS, v_items=[w1], v_mode="closed")
            self.assertEqual(st.get("V_added", 0), 0, atom)
        kifs2 = (("kif", ("ktr", "udp"), ("z", 0, 2)), ("kif", ("ktr", "udp"), ("lf", 1, 1, "big", 0, "eq")),
                 ("kif", ("ktr", "udp"), ("sum", 0, 2, 0)))
        for atom in kifs2:                                               # consequent spans cover byte 1
            out, st = H.transform((atom,), self.POS, v_items=[w1], v_mode="closed")
            self.assertEqual(st.get("V_added", 0), 0, atom)
        for atom in kifs + kifs2:                                        # w2 at offset 0 covers bytes 0-1: all block
            out, st = H.transform((atom,), self.POS, v_items=[w2], v_mode="closed")
            self.assertEqual(st.get("V_added", 0), 0, atom)
        for atom in (("kif", ("kb", 3, 7), ("lset", frozenset({4}))), ("kif", ("ktr", "udp"), ("lf", 2, 1, "big", 0, "eq")),
                     ("kif", ("ktr", "udp"), ("z", 2, 4))):             # bytes elsewhere: no block
            out, st = H.transform((atom,), self.POS, v_items=[w1], v_mode="closed")
            self.assertEqual(st["V_added"], 1, atom)
        e1 = ("e", 1, frozenset({ord("z")}))
        out, st = H.transform((e1,), self.POS, v_items=[w2], v_mode="closed")
        self.assertEqual(st["V_added"], 1)
        e0 = ("e", 0, frozenset({ord("z")}))                            # end-relative: does not block (RT-15 F4)
        it = item(item_id="a", kind="binary", offset=1, width=1, byte_order="be", values=[3])
        out, st = H.transform((e0,), self.POS, v_items=[it], v_mode="closed")
        self.assertEqual(st["V_added"], 1)

    def test_driver_order_check_voids_a_violation(self):
        ok = {("b0", ""): [0b0011], ("VW", ""): [0b0111], ("VC", ""): [0b0101], ("VW", "locrand/0"): [0b1011],
              ("VC", "locrand/0"): [0b1000], ("G", ""): [0b1], ("GVW", ""): [0b11], ("GVC", ""): [0b10]}
        self.assertEqual(R.order_violations(ok, "f"), [])
        for key, val in ((("VW", ""), [0b0101]), (("VC", "locrand/0"), [0b0100]), (("GVW", ""), [0b10])):
            bad = dict(ok)
            bad[key] = val
            self.assertEqual(len(R.order_violations(bad, "f")), 1, key)


class FoldAndControlTest(unittest.TestCase):
    """RT-14 O2: the fold check, and the fact that every mode and control reads only the training positives given."""

    def test_fold_check(self):
        R.check_fold(types.SimpleNamespace(pos=0b0011, train=0b0111), 0b1000)
        for pos, train, test in ((0b0011, 0b0111, 0b0001), (0b0011, 0b1111, 0b1000), (0b1011, 0b0011, 0b0100)):
            with self.assertRaises(AssertionError):
                R.check_fold(types.SimpleNamespace(pos=pos, train=train), test)

    def test_observed_comes_from_the_given_positives_only(self):
        it = item(item_id="c", kind="binary", offset=0, width=1, byte_order="be", values=[9])
        vocab = {"t1": [it], "t2": [dict(it, item_id="d", values=[8])]}
        pos = pos_of([b"\x01", b"\x02"])
        variants = [vocab] + [H.control_locrand(vocab, "m", 0), H.control_derange(vocab, "m", 0)[0],
                              H.control_random(vocab, "m", 0)]
        for v in variants:
            for mode in ("widen", "closed"):
                out, _ = H.transform((("b", 0, frozenset({1, 2})),), pos, v_items=v["t1"], v_mode=mode)
                vals = out[0][2][2]
                self.assertTrue({1, 2} <= vals and 3 not in vals)

    def test_controls_are_seeded_and_keep_their_shape(self):
        vocab = {"t%d" % i: [item(item_id="a", kind="binary", offset=i, width=2, byte_order="be", values=[1, 2, 3]),
                             item(item_id="k", kind="text", token_position=0, case_sensitive=True,
                                  keywords=["Ab1"])] for i in range(3)}
        vocab["tx"] = [item(item_id="k", kind="text", token_position=0, case_sensitive=True, keywords=["zz"])]
        a, b = H.control_locrand(vocab, "m", 3), H.control_locrand(vocab, "m", 3)
        self.assertEqual(a, b)
        self.assertNotEqual(a, H.control_locrand(vocab, "m", 4))
        self.assertEqual(a["t1"][0]["offset"], 1)
        self.assertEqual(len(a["t1"][0]["values"]), 3)
        self.assertEqual([H._cls(c) for c in a["t1"][1]["keywords"][0]], ["u", "l", "d"])
        der, mapping = H.control_derange(vocab, "m", 0)
        self.assertTrue(all(mapping[t] != t for t in ("t0", "t1", "t2")))
        self.assertIsNone(mapping["tx"])
        self.assertNotIn("tx", der)
        rnd = H.control_random(vocab, "m", 0)
        self.assertEqual([it["item_id"] for it in rnd["t0"]], ["a", "k"])
        self.assertEqual(H.value_share(vocab["t0"], vocab["t0"]), 1.0)
        hv = {"h": [item(item_id="h", kind="text", header_name="Content-Type", case_sensitive=False, keywords=["x"])]}
        for ctl in (H.control_locrand, H.control_random):
            got = ctl(hv, "m", 1)["h"][0]["header_name"]
            self.assertNotEqual(got, "Content-Type")
            self.assertEqual([H._cls(c) for c in got], [H._cls(c) for c in "Content-Type"])


class VocabAndDriverGuardTest(unittest.TestCase):
    def test_check_vocab(self):
        ok = dict(HDR, token="t", items=[item(item_id="a", kind="binary", offset=0, width=1, byte_order="be",
                                              values=[1])])
        self.assertEqual(len(H.check_vocab(ok, "t")), 1)
        no_date = dict(ok)
        no_date.pop("date")
        bad = [dict(ok, token="u"), dict(ok, schema="x"), dict(ok, extra=1), no_date,
               dict(ok, items=[dict(ok["items"][0], note="x")]),
               dict(ok, items=[dict(ok["items"][0], field="")]),
               dict(ok, items=[dict({k: v for k, v in ok["items"][0].items() if k != "values"}, open=False)]),
               dict(ok, items=[dict(ok["items"][0], width=3)]),
               dict(ok, items=[dict(ok["items"][0], offset=True)]),
               dict(ok, items=[dict(ok["items"][0], values=[True])]),
               dict(ok, items=[dict(ok["items"][0], width=True)]),
               dict(ok, items=[dict(ok["items"][0], values=[256])]),
               dict(ok, items=[dict(ok["items"][0], source_url="")]),
               dict(ok, items=[dict(ok["items"][0], open=True)]),
               dict(ok, items=[item(item_id="k", kind="text", token_position=0, case_sensitive=True,
                                    keywords=["a b"])])]
        for d in bad:
            with self.assertRaises(SystemExit):
                H.check_vocab(d, "t")

    def test_vocab_for_a_non_design_family_voids(self):
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "0fb4af4a.json"), "w") as f:
            json.dump(dict(HDR, token="0fb4af4a", items=[]), f)
        man = os.path.join(d, "MANIFEST")
        open(man, "w").close()
        with self.assertRaises(SystemExit) as cm:
            R.load_vocab(d, man)
        self.assertIn("VOID", str(cm.exception))

    def test_validator_counts_classes_and_prints_no_content(self):
        d = tempfile.mkdtemp()
        items = [item(item_id="1", kind="binary", offset=0, width=1, byte_order="be", values=[171]),
                 item(item_id="2", kind="binary", offset=1, width=2, byte_order="le", ranges=[[1, 2]]),
                 item(item_id="3", kind="binary", offset=1, width=4, byte_order="be", values=[7]),
                 item(item_id="4", kind="binary", offset=2, width=1, byte_order="be", open=True),
                 item(item_id="5", kind="text", token_position=0, case_sensitive=True, keywords=["SECRETWORD"]),
                 item(item_id="6", kind="text", token_position=2, case_sensitive=True, keywords=["x"]),
                 item(item_id="7", kind="text", header_name="Hdr", case_sensitive=False, keywords=["y"])]
        with open(os.path.join(d, "aa.json"), "w") as f:
            json.dump(dict(HDR, token="aa", items=items), f)
        with open(os.path.join(d, "bb.json"), "w") as f:
            json.dump(dict(HDR, token="zz", items=[]), f)
        res = LV.validate(d)
        self.assertEqual(res["aa"]["classes"], {"w1": 1, "w2": 1, "w4_no_coverage": 1, "tok0": 1, "tok_gt0": 1,
                                                "header": 1, "open": 1})
        self.assertIn("refused", res["bb"])
        text = json.dumps(res)
        for secret in ("SECRETWORD", "171", "Hdr", "example.invalid"):
            self.assertNotIn(secret, text)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(LV.main(["--vocab-dir", d]), 1)

    def test_run_needs_a_matching_count(self):
        pins = {"lsk_hook_sha256": "h", "controls_k": 20}
        d = tempfile.mkdtemp()
        path = os.path.join(d, "lsk_count.json")
        with self.assertRaises(SystemExit):
            R.check_count(None, pins, ("b0", "G"))
        with open(path, "w") as f:
            json.dump({"mode": "count", "void": [], "pins": dict(pins, controls_k=5),
                       "summary": {"arms": {"G": {"opportunity_rows": 9}}}}, f)
        with self.assertRaises(SystemExit):
            R.check_count(path, pins, ("b0", "G"))                       # made with another K
        with open(path, "w") as f:
            json.dump({"mode": "count", "void": [], "pins": pins,
                       "summary": {"arms": {"G": {"opportunity_rows": 9}, "G-G1": {"opportunity_rows": 5}}}}, f)
        low, _ = R.check_count(path, pins, ("b0", "G", "G-G1"))
        self.assertEqual(low, {"G-G1"})
        with self.assertRaises(SystemExit):
            R.check_count(path, pins, ("b0", "G-G2"))                    # arm without a count

    def test_driver_refusals(self):
        out = tempfile.mkdtemp()
        with self.assertRaises(SystemExit):
            R.main(["run", "--out", out])                               # out exists
        fresh = os.path.join(tempfile.mkdtemp(), "new")
        with self.assertRaises(SystemExit):
            R.main(["run", "--out", fresh, "--arms", "VW"])             # V arm without vocabulary
        with self.assertRaises(SystemExit):
            R.main(["run", "--out", fresh, "--vocab-dir", out])         # vocab without manifest
        with self.assertRaises(SystemExit):
            R.main(["run", "--out", fresh, "--arms", "b0,X"])           # unknown arm


if __name__ == "__main__":
    unittest.main()
