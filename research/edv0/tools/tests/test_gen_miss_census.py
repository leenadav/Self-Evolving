"""gen_miss_census: the pure classes and an end-to-end run on a synthetic D0 tree, ledger and rows (no recorded data)."""
import json
import os
import sys
import tempfile
import unittest

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, TOOLS)
import gen_miss_census as G   # noqa: E402

EDV0 = os.path.join(os.path.dirname(os.path.dirname(TOOLS)), "evo", "edv0")
PATH = "go/internal/p/p.go"
SRC = "package p\n\nfunc f(n int) bool {\n\treturn n == 0x10\n}\n\nfunc g(n int) bool {\n\treturn n > 3\n}\n"
LIB = "package q\n\nvar a = %s\n"


class Fixture:
    def __init__(self, td, new_lit="0x12", knowledge_values=(), lib_tokens=(), sites=("%s:3-5 m1" % PATH,), order_extra=(),
                 e_in_order_at=None, stage="S3"):
        self.d0 = os.path.join(td, "d0")
        os.makedirs(os.path.join(self.d0, "go/internal/p"))
        os.makedirs(os.path.join(self.d0, "go/internal/q"))
        with open(os.path.join(self.d0, PATH), "w") as f:
            f.write(SRC)
        for i, t in enumerate(lib_tokens):   # one file per token: a token in more files ranks higher in the library
            for j in range(t[1]):
                with open(os.path.join(self.d0, "go/internal/q/l%d_%d.go" % (i, j)), "w") as f:
                    f.write(LIB % t[0])
        self.diff = G.unified(PATH, SRC, SRC.replace("0x10", new_lit))
        self.eid = G.e_id(self.diff)
        order = list(order_extra)
        if e_in_order_at is not None:
            order = ["oFILL%04d" % i for i in range(e_in_order_at - 1)] + [self.eid] + order
        recs = [{"payload": {"stage": "localize", "gap": "G1", "sites": list(sites)}},
                {"payload": {"stage": "knowledge_in", "gap": "G1", "record": {"kind": "field_values", "payload": {"values": list(knowledge_values)}}}},
                {"payload": {"stage": "knowledge_hash", "gap": "G1", "knowledge_sha256": "ab" * 32}},
                {"payload": {"stage": "order", "gap": "G1", "n_candidates": len(order), "order": [[x, "t", {}] for x in order]}},
                {"payload": {"stage": "knowledge_in", "gap": "G1", "record": {"kind": "field_values", "payload": {"values": [999]}}}}]
        self.ledger = os.path.join(td, "run.jsonl")
        with open(self.ledger, "w") as f:
            f.write("".join(json.dumps(r) + "\n" for r in recs))
        with open(os.path.join(td, "e.diff"), "w") as f:
            f.write(self.diff)
        rows = os.path.join(td, "rows.json")
        with open(rows, "w") as f:
            json.dump({"rows": [{"knockout": "x:k1", "classifier_stage": {"main": stage, "withheld": stage}},
                                {"knockout": "x:k2", "classifier_stage": {"main": "S1", "withheld": "S1"}}]}, f)
        self.spec = os.path.join(td, "spec.json")
        with open(self.spec, "w") as f:
            json.dump({"rows": [rows], "units": {"x:k1": {"gap_label": "g01", "ledger": self.ledger, "gap_key": "G1", "d0_dir": self.d0,
                                                          "e_diff": os.path.join(td, "e.diff"), "expect_e_id": self.eid}}}, f)

    def run(self):
        import io
        import contextlib
        with contextlib.redirect_stdout(io.StringIO()):
            return G.run(self.spec, EDV0)


class Pure(unittest.TestCase):
    def test_self_test(self):
        G.self_test()

    def test_read_ledger_stops_at_first_order(self):
        with tempfile.TemporaryDirectory() as td:
            fx = Fixture(td, knowledge_values=[1, 2])
            led = G.read_ledger(fx.ledger, "G1")
            self.assertEqual(len(led["knowledge"]), 1)   # the record after the order record belongs to a later round
            self.assertEqual(led["sites"], ["%s:3-5 m1" % PATH])


class EndToEnd(unittest.TestCase):
    def one(self, **k):
        with tempfile.TemporaryDirectory() as td:
            res = Fixture(td, **k).run()
            return res

    def test_c2_value_absent(self):
        res = self.one(knowledge_values=[1, 2])
        u = res["units"][0]
        self.assertEqual((u["reading_A"]["class"], u["reading_B"]["class"]), ("C2", "C2"))
        self.assertTrue(u["e_id_matches_expected"] and u["covered"] and u["d0_line_equals_e_old"] and u["e_diff_format_equals_loop"])
        self.assertTrue(u["control"]["rank_agrees_with_operator"])
        self.assertFalse(u["control"]["e_generated_uncapped"])
        self.assertEqual(res["tally"]["n"], 1)
        self.assertEqual(res["in_scope_stage_without_spec"], [])

    def test_c3_beyond_knowledge_cap(self):
        res = self.one(knowledge_values=list(range(100, 110)) + [0x12])
        u = res["units"][0]
        self.assertEqual((u["reading_A"]["class"], u["reading_B"]["class"], u["ranks"]["knowledge"]), ("C3", "C3", 11))
        self.assertTrue(u["control"]["e_generated_uncapped"] and not u["control"]["e_generated_cap"])
        self.assertTrue(u["control"]["rank_agrees_with_operator"])

    def test_library_rank_counts_like_the_operator(self):
        # library tokens 0x10 (current: skipped), 7, 8, 0x12 by file count; E's value is library slot 3
        res = self.one(lib_tokens=[("0x10", 5), ("7", 4), ("8", 3), ("0x12", 2)])
        u = res["units"][0]
        self.assertEqual(u["ranks"]["library"], 3)
        self.assertEqual(u["reading_B"]["class"], G.NO_CLASS_EMITTED)   # emitted under the cap, missing from the order
        self.assertEqual(u["reading_A"]["class"], "C2")  # reading A: not in the knowledge list
        self.assertTrue(u["control"]["e_generated_cap"] and u["control"]["rank_agrees_with_operator"])
        self.assertEqual(u["control"]["regen_in_order"], 0)

    def test_c1_outside_sites_and_c6_printed(self):
        res = self.one(knowledge_values=[0x12], sites=("%s:7-9 m1" % PATH,), e_in_order_at=70, stage="S4a")
        u = res["units"][0]
        self.assertEqual(u["reading_A"]["class"], "C1")
        self.assertIs(u["reading_B"]["tests"]["C6"], True)
        self.assertEqual(u["distinct_position"], 70)

    def test_c6_generated_late(self):
        res = self.one(knowledge_values=[0x12], e_in_order_at=89, stage="S4a")
        self.assertEqual(res["units"][0]["reading_B"]["class"], "C6")

    def test_library_beyond_cap_differs_by_reading(self):
        toks = [("%d" % (40 + i), 12 - i) for i in range(9)] + [("0x12", 2)]   # no tie with the 1-file tokens (walk order breaks ties)
        u = self.one(lib_tokens=toks)["units"][0]
        self.assertEqual((u["ranks"]["library"], u["reading_A"]["class"], u["reading_B"]["class"]), (10, "C2", "C3"))
        self.assertTrue(u["control"]["rank_agrees_with_operator"])

    def test_no_localize_record_is_not_available(self):
        with tempfile.TemporaryDirectory() as td:
            fx = Fixture(td, knowledge_values=[1])
            recs = [json.loads(x) for x in G.read(fx.ledger).splitlines()]
            with open(fx.ledger, "w") as f:
                f.write("".join(json.dumps(r) + "\n" for r in recs if r["payload"]["stage"] != "localize"))
            u = fx.run()["units"][0]
        self.assertEqual(u["reading_A"]["tests"]["C1"], G.NA)
        self.assertTrue(u["reading_A"]["provisional"])
        self.assertEqual(u["reading_A"]["class"], "C2")

    def test_empty_localize_record_is_not_available(self):
        u = self.one(knowledge_values=[1], sites=())["units"][0]
        self.assertEqual((u["reading_B"]["tests"]["C1"], u["covered"]), (G.NA, None))

    def test_condition_term_add_is_unclassified(self):
        u = self.one(new_lit="0x10 || n == 0x12", e_in_order_at=80, stage="S4a")["units"][0]
        self.assertEqual(u["shape"], "condition term add")
        self.assertEqual(u["operator"], "value_set_extend")
        for rd in ("A", "B"):
            self.assertEqual(u["reading_" + rd]["class"], "UNCLASSIFIED (shape condition term add: operator exists, value test not defined)")
            self.assertIs(u["reading_" + rd]["tests"]["C6"], True)   # C6's condition still printed
            self.assertEqual(u["reading_" + rd]["tests"]["C2"], G.UNDEF)

    def test_within_63_excluded(self):
        res = self.one(knowledge_values=[0x12], e_in_order_at=12, stage="S4a-sys")
        self.assertEqual(res["units"], [])
        self.assertEqual(res["excluded_within_63"][0]["distinct_position"], 12)

    def test_output_carries_no_value_or_path(self):
        res = self.one(knowledge_values=[0x12])
        s = json.dumps(res["units"])
        self.assertNotIn("0x12", s)
        self.assertNotIn(PATH, s)


if __name__ == "__main__":
    unittest.main()
