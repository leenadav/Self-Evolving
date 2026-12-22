"""LSK-1 hook (lsk_hook.py) and driver guards (lsk_run.py). No traffic file and no vocabulary file needed."""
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

H.register(core, m_text)
SRC = {"source_url": "https://example.invalid/spec", "source_section": "1.1", "source_class": "SPEC"}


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
        self.assertIn("accept", out[0][2][3])

    def test_widen_never_rejects_what_the_base_accepts_and_closed_keeps_training_positives(self):
        rng = random.Random(7)
        for _ in range(300):
            msgs = [bytes(rng.randrange(256) for _ in range(rng.randint(2, 8))) for _ in range(4)]
            pos = pos_of(msgs, units=[0, 1, 2, 3])
            conj = tuple(("b", j, frozenset(m[j] for m in msgs if len(m) > j)) for j in range(3))
            items = [item(item_id=str(i), kind="binary", offset=rng.randrange(6), width=rng.choice((1, 2)),
                          byte_order=rng.choice(("be", "le")), values=[rng.randrange(256) for _ in range(2)])
                     for i in range(3)]
            for g in (False, True):
                base, _ = H.transform(conj, pos, g=g)
                wid, _ = H.transform(conj, pos, g=g, v_items=items, v_mode="widen")
                clo, _ = H.transform(conj, pos, g=g, v_items=items, v_mode="closed")
                for _ in range(20):
                    m = bytes(rng.randrange(256) for _ in range(rng.randint(0, 8)))
                    if holds_all(base, m):
                        self.assertTrue(holds_all(wid, m))
                for m in msgs:
                    self.assertTrue(holds_all(clo, m), (conj, items, m))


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


class VocabAndDriverGuardTest(unittest.TestCase):
    def test_check_vocab(self):
        ok = {"schema": H.SCHEMA, "token": "t", "items": [item(item_id="a", kind="binary", offset=0, width=1,
                                                               byte_order="be", values=[1])]}
        self.assertEqual(len(H.check_vocab(ok, "t")), 1)
        bad = [dict(ok, token="u"), dict(ok, schema="x"),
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
            json.dump({"schema": H.SCHEMA, "token": "0fb4af4a", "items": []}, f)
        man = os.path.join(d, "MANIFEST")
        open(man, "w").close()
        with self.assertRaises(SystemExit) as cm:
            R.load_vocab(d, man)
        self.assertIn("VOID", str(cm.exception))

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
