"""Typed admission (record-only, dev): run/threshold.py type_term / negatives / search(typing=True) and the driver's
`typed_admission` record. No Go build is run."""
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from run import threshold as TS   # noqa: E402
import test_threshold as TT   # noqa: E402

EX = TS.EXACT_ON_DEV


class TypeTerm(unittest.TestCase):
    def test_lower_bound(self):   # `x < k` rejects: positives need k <= min(pos), rejected negatives need k > max(neg)
        self.assertEqual(TS.type_term("<", [36, 44], [35]), {"claim": EX, "lo": 36, "hi": 36})
        self.assertEqual(TS.type_term("<", [36, 44], [20]), {"claim": "CLASS", "lo": 21, "hi": 36})
        self.assertEqual(TS.type_term("<", [36], []), {"claim": "CLASS", "lo": None, "hi": 36})
        self.assertEqual(TS.type_term("<", [36], [40])["claim"], "abstain")

    def test_upper_bound(self):   # `x > k` rejects: k >= max(pos), k < min(neg)
        self.assertEqual(TS.type_term(">", [60, 64], [65, 90]), {"claim": EX, "lo": 64, "hi": 64})
        self.assertEqual(TS.type_term(">", [64], [100]), {"claim": "CLASS", "lo": 64, "hi": 99})
        self.assertEqual(TS.type_term(">", [], [100]), {"claim": "CLASS", "lo": None, "hi": 99})
        self.assertEqual(TS.type_term(">", [64], [64])["claim"], "abstain")

    def test_inclusive_operators(self):
        self.assertEqual(TS.type_term(">=", [64], [65]), {"claim": EX, "lo": 65, "hi": 65})
        self.assertEqual(TS.type_term("<=", [36], [35]), {"claim": EX, "lo": 35, "hi": 35})
        self.assertEqual(TS.type_term("<=", [36], [30])["claim"], "CLASS")

    def test_value_sets_are_never_exact(self):
        self.assertEqual(TS.type_term("!=", [2, 1], [3])["claim"], "CLASS")
        t = TS.type_term("!=", [2], [2, 3])
        self.assertEqual((t["claim"], t["conflict"]), ("abstain", [2]))
        self.assertEqual(TS.type_term("==", [1], [2])["claim"], "abstain")


class Ad(TT.FakeAd):
    def __init__(self):
        TT.FakeAd.__init__(self)
        self.meta.append({"input_id": "u4", "label": "identified other"})
        self.by_id = {m["input_id"]: m for m in self.meta}


class Negatives(unittest.TestCase):
    def test_supplied_reads_rejection_labels_withheld_reads_none(self):
        self.assertEqual(TS.negatives(Ad(), {}, "supplied", {"g1", "p2"}), ["n3"])
        self.assertEqual(TS.negatives(Ad(), {}, "withheld", {"g1", "p2"}), ["n3", "u4"])

    def test_search_typing_rides_on_the_same_replay(self):
        site = {"path": "f.go", "start_line": 1, "end_line": len(TT.LINES)}
        pid = "f_go_%d_0" % TT.line_of("len(data) < 37")
        calls = []

        def runner(diff, ids):
            calls.append(list(ids))
            return {"g1": "EVOPROBE%s 36\n" % pid, "p2": "EVOPROBE%s 44\n" % pid, "n3": "EVOPROBE%s 20\n" % pid,
                    "u4": "EVOPROBE%s 50\n" % pid}   # u4 is not rejected by the term (50 >= 37): no constraint
        out0, info0 = TS.search(Ad(), [site], {}, {}, lambda p: TT.SRC, TT.unified, runner=runner)
        out1, info1 = TS.search(Ad(), [site], {}, {}, lambda p: TT.SRC, TT.unified, runner=runner, typing=True, labels="withheld")
        self.assertEqual(calls, [["g1", "p2"], ["g1", "n3", "p2", "u4"]])
        self.assertNotIn("_typing", info0)
        self.assertEqual(out0[0]["new"], out1[0]["new"] if out1 else None, "typing changes no proposal")
        ty = info1["_typing"]
        self.assertEqual((ty["n_negatives"], ty["negatives_by"]), (3, "label-free"))
        self.assertEqual({k: (v["pos"], v["neg"]) for k, v in ty["terms"].items()}, {pid: ([36], [20])})


class DriverRecord(unittest.TestCase):
    def fake(self, typing):
        recs = []
        return types.SimpleNamespace(_typing=typing, store=types.SimpleNamespace(append=lambda *a: recs.append(a[2]))), recs

    def test_record(self):
        from run import edv0 as E
        term = {"path": "f.go", "line": 4, "term": 0, "op": "<", "k": 37, "pos": [36, 44], "neg": [20]}
        ty = {"terms": {"x": term}, "by_diff": {"D": {"path": "f.go", "line": 4, "term": 0, "value": 36}},
              "family": ("fam", "acquired"), "positives": 2, "n_negatives": 1, "negatives_by": "label-free"}
        f, recs = self.fake({"G": ty})
        E.Run.type_admission(f, "G", "D")
        E.Run.type_admission(f, "G", "OTHER")
        E.Run.type_admission(f, "H", "D")
        r = recs[0]
        self.assertEqual((r["claim"], r["lo"], r["hi"], r["admitted_in_class"], r["record_only"]), ("CLASS", None, 36, True, True))
        self.assertEqual(r["if_negatives_bind"], {"claim": "CLASS", "lo": 21, "hi": 36})
        self.assertEqual([x["claim"] for x in recs[1:]], ["untyped", "untyped"])

    def test_negatives_never_shrink_the_claim(self):
        """A negative the term rejects may be rejected by a later guard once the term is relaxed: G is recorded beside the
        claim, never used. Dev set 2's opaque bound: G conflicts with the positives although the true constant is valid."""
        from run import edv0 as E
        t1 = {"path": "f.go", "line": 4, "term": 0, "op": ">", "k": 100, "pos": [160], "neg": [108]}
        t2 = {"path": "f.go", "line": 9, "term": 0, "op": ">", "k": 3, "pos": [5], "neg": []}
        by = {"D": {"path": "f.go", "line": 4, "term": 0, "value": 160}}
        f, recs = self.fake({"G": {"terms": {"a": t1}, "by_diff": by}, "H": {"terms": {"a": t1, "b": t2}, "by_diff": by}})
        E.Run.type_admission(f, "G", "D")
        E.Run.type_admission(f, "H", "D")
        self.assertEqual([(r["claim"], r["lo"], r["hi"]) for r in recs], [("CLASS", 160, None)] * 2)
        self.assertEqual(recs[0]["if_negatives_bind"]["claim"], "abstain")
        self.assertEqual((recs[0]["other_consistent_terms"], recs[1]["other_consistent_terms"]), ([], ["f.go:9#0"]))


class DriverWiring(unittest.TestCase):
    def test_off_by_default_and_needs_threshold_search(self):
        import test_route as TR
        r, _, recs = TR.DriverWiring.run_toy(TR.DriverWiring(), typed_admission=True)
        self.assertFalse(r.typed_admission)
        self.assertNotIn("typed_admission", recs[0])
        _, s0, recs0 = TR.DriverWiring.run_toy(TR.DriverWiring(), threshold_search=True)
        r1, s1, recs1 = TR.DriverWiring.run_toy(TR.DriverWiring(), threshold_search=True, typed_admission=True)
        self.assertTrue(r1.typed_admission and recs1[0]["typed_admission"])
        self.assertNotIn("typed_admission", recs0[0])
        self.assertEqual((s0["streak"], len(s0["admitted"])), (s1["streak"], len(s1["admitted"])))
        typed = [p for p in recs1 if p.get("stage") == "typed_admission"]
        self.assertTrue(typed and all(p["claim"] == "untyped" for p in typed), "toy admissions are not threshold edits")
        self.assertEqual(len(typed), len(s1["admitted"]))
        self.assertEqual([p.get("stage") for p in recs0[1:]], [p.get("stage") for p in recs1[1:] if p.get("stage") != "typed_admission"])


if __name__ == "__main__":
    unittest.main()
