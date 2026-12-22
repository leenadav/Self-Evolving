"""lsk_hook.py: vocabulary loading, item semantics, supplied tagging, control rotation. No traffic file needed."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "..", "fable_dev"))
import fable_b0 as F  # noqa: E402
import lsk_hook as L  # noqa: E402
import core  # noqa: E402
import m_text  # noqa: E402

A, B = F.SEL_DESIGN[0], F.SEL_DESIGN[1]


def vocab_file(d, fam, items, family=None):
    with open(os.path.join(d, fam + ".json"), "w") as f:
        json.dump({"schema": L.SCHEMA, "family": family or fam, "items": items}, f)


ENUM = {"id": "e1", "kind": "enum", "anchor": "start", "offset": 1, "values": [7], "mode": "seed"}


class LoadTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def test_valid_file_loads_with_sha(self):
        vocab_file(self.d, A, [ENUM])
        v = L.load_vocab(self.d, F.SEL_DESIGN)
        self.assertEqual(list(v), [A])
        self.assertEqual(v[A][2], A)
        self.assertEqual(len(v[A][1]), 64)

    def test_refusals(self):
        bad = [
            (A, [ENUM], B),                                       # family field is not the file name
            ("0fb4af4a", [ENUM], None),                           # not a target (a SEL-FINAL token)
            (A, [dict(ENUM, values=[300])], None),                # not a byte
            (A, [dict(ENUM, mode="widen")], None),
            (A, [{"id": "k", "kind": "keywords", "words": ["a b"], "case": "sensitive", "mode": "seed"}], None),
            (A, [{"id": "x", "kind": "spec"}], None),
        ]
        for fam, items, family in bad:
            d = tempfile.mkdtemp()
            vocab_file(d, fam, items, family)
            with self.assertRaises(SystemExit):
                L.load_vocab(d, F.SEL_DESIGN)

    def test_shuffled_control_rotates_so_no_family_keeps_its_own(self):
        for fam in (A, B, F.SEL_DESIGN[2]):
            vocab_file(self.d, fam, [dict(ENUM, id=fam)])
        v = L.load_vocab(self.d, F.SEL_DESIGN, "shuffled")
        self.assertTrue(all(v[f][2] != f for f in v))
        self.assertEqual(sorted(v[f][2] for f in v), sorted(v))
        one = tempfile.mkdtemp()
        vocab_file(one, A, [ENUM])
        with self.assertRaises(SystemExit):
            L.load_vocab(one, F.SEL_DESIGN, "shuffled")


class ItemTest(unittest.TestCase):
    POS = [b"\x01\x05xy", b"\x01\x06zz"]

    def test_enum_seed_widens_only_an_existing_atom(self):
        conj = (("b", 1, frozenset({5, 6})), ("lmin", 2))
        out, used = L.apply_items(conj, [ENUM], self.POS)
        self.assertEqual(out[0], ("lsk.b", 1, frozenset({5, 6, 7})))
        self.assertEqual(used, ["e1"])
        out, used = L.apply_items((("lmin", 2),), [ENUM], self.POS)
        self.assertEqual(out, (("lmin", 2),))
        self.assertEqual(used, [])

    def test_enum_close_locks_with_training_values(self):
        it = dict(ENUM, mode="close", values=[9])
        out, _ = L.apply_items((("b", 1, frozenset({5})),), [it], self.POS)
        self.assertEqual(out, (("lsk.b", 1, frozenset({5, 6, 9})),))
        for m in self.POS:
            self.assertTrue(all(core.holds(a, m) for a in out))
        end = dict(it, anchor="end", offset=0)
        out, _ = L.apply_items((), [end], self.POS)
        self.assertEqual(out, (("lsk.e", 0, frozenset({ord("y"), ord("z"), 9})),))

    def test_keywords(self):
        pos = [b"GET /a\r\n", b"get /b\r\n"]
        req = {"id": "k", "kind": "keywords", "words": ["PUT"], "case": "insensitive", "mode": "require"}
        out, _ = L.apply_items((), [req], pos)
        self.assertEqual(out, (("lsk.kw", 1, frozenset({b"put", b"get"})),))
        self.assertTrue(core.holds(out[0], b"Put x"))
        self.assertFalse(core.holds(out[0], b"DEL x"))
        seed = dict(req, mode="seed")
        conj = (("t.tok1", ("id",), b" ", 1, frozenset({b"get"})),)
        out, _ = L.apply_items(conj, [seed], pos)
        self.assertEqual(out, (("lsk.tok1", ("id",), b" ", 1, frozenset({b"get", b"put"})),))

    def test_supplied_kinds_evaluate_like_acquired(self):
        msgs = [b"", b"\x01", b"\x01\x05", b"\x01\x07\x00", b"GET x", b"put y"]
        pairs = [(("b", 1, frozenset({5})), ("lsk.b", 1, frozenset({5}))),
                 (("e", 0, frozenset({0})), ("lsk.e", 0, frozenset({0}))),
                 (("t.tok1", ("id",), b" ", 1, frozenset({b"get"})), ("lsk.tok1", ("id",), b" ", 1, frozenset({b"get"})))]
        for acq, sup in pairs:
            for m in msgs:
                self.assertEqual(core.holds(acq, m), core.holds(sup, m), (acq, m))
        self.assertTrue(L.is_supplied(pairs[0][1:]))
        self.assertFalse(L.is_supplied(pairs[0][:1]))


L.register(core.EXTRA, core.holds, m_text._ev)


class InstallTest(unittest.TestCase):
    """install() on a stand-in nested module: the outer learner of a family with a file applies it, others do not."""

    def test_outer_learner_applies_only_for_the_scored_family(self):
        import types
        msgs = [b"\x01\x05", b"\x01\x06"]
        task = types.SimpleNamespace(pos=0b11, U=types.SimpleNamespace(msgs=msgs))
        seen = {}

        def orig_make(E, tau, cover, gate=0, clean=None):
            return lambda t: [(("b", 1, frozenset({5, 6})),)]

        class Bench:
            targets = ["fam-a", "fam-b"]
            bang = 0

            def related(self, label):
                return 0

            def cv(self, label, learner, removed=0, ctx=None, detail=False):
                rule = learner(task)
                seen.setdefault(label, []).append(rule)
                r = {k: 0 for k in ("tp", "n", "fpb", "nb", "fpo", "no", "fpb_own", "units", "abst")}
                r.update(miss_rows=[], fp_rows=[], rules=[rule])
                return r

        nested = types.SimpleNamespace(_W={"B": Bench()}, make_learner=orig_make,
                                       engine=lambda e: types.SimpleNamespace(prior=lambda **k: None),
                                       slim=lambda r: {"tp": r["tp"]})

        def orig_outer(args):
            B = nested._W["B"]
            fo = B.targets[args[0]]
            B.cv(fo, nested.make_learner(None, 0.1, 0, 0))
            return fo, {}
        nested._outer_fo = orig_outer
        fa = L.tok("fam-a")
        vocab = {fa: ([dict(ENUM, values=[9])], "0" * 64, fa)}
        out = tempfile.mkdtemp()
        L.install(nested, vocab, out)
        L.set_part("result")
        nested._outer_fo((0, [("gt-plain", 0, 0.1, 0)], False))
        nested._outer_fo((1, [("gt-plain", 0, 0.1, 0)], False))
        self.assertEqual(seen["fam-a"][0], [(("lsk.b", 1, frozenset({5, 6, 9})),)])
        self.assertEqual(seen["fam-b"][0], [(("b", 1, frozenset({5, 6})),)])
        with open(os.path.join(out, "lsk", "result", fa + ".json")) as f:
            split = json.load(f)
        self.assertEqual(split["by_config"]['["gt-plain", 0, 0.1, 0]']["folds_source_supplied"], 1)
        self.assertFalse(os.path.exists(os.path.join(out, "lsk", "result", L.tok("fam-b") + ".json")))
        self.assertIsNone(L._S["fam"])


class FlagTest(unittest.TestCase):
    def test_flag_combinations_refused(self):
        base = ["--fable-dev", ".", "--traffic", "t", "--split", "s", "--out", tempfile.mkdtemp()]
        with self.assertRaises(SystemExit):
            F.main(base + ["--lsk-control", "shuffled"])
        with self.assertRaises(SystemExit):
            F.main(base + ["--lsk-vocab", ".", "--final-pass", "0" * 64, "--rule", __file__])

    def test_flag_off_does_not_import_the_hook(self):
        import inspect
        src = inspect.getsource(F.run_nested)
        self.assertIn("if lsk is not None:", src)
        self.assertLess(src.index("if lsk is not None:"), src.index("import lsk_hook"))


if __name__ == "__main__":
    unittest.main()
