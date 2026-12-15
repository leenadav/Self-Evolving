"""CF C2/C3/C6 (15 Dec): under --counted, SYSTEM's synth is off or 'auto' with engine projection iff auto, the arms record
neither; with 'auto', SYSTEM's ledger orders are recomputed from their counts and AUTO_RULE is in both documents."""
import ast
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import check_setup as C   # noqa: E402

EDV0 = os.path.join(HERE, "..", "..", "..", "..", "evo", "edv0")


def rs(**extra):
    p = {"stage": "run_start"}
    p.update(extra)
    return {"seq": 0, "payload": p}


def synth_in(order="first", nt=1, nc=2, na=0, flag="auto", ids=None):
    return {"seq": 5, "payload": {"stage": "synth_in", "gap": "G1", "synth_flag": flag, "order": order, "n_targets": nt,
                                  "n_candidates": nc, "n_answered": na,
                                  "candidate_ids": ids if ids is not None else ["c%d" % i for i in range(nc)]}}


def acquired(gap="G1", targets=("t1",)):
    """The ledger records of an acquired gap: one knowledge_in structure record per target, then knowledge_hash."""
    out = [{"seq": 2, "payload": {"stage": "knowledge_in", "gap": gap, "record": {"kind": "structure", "payload": {"target": t}}}}
           for t in targets]
    return out + [{"seq": 3, "payload": {"stage": "knowledge_hash", "gap": gap, "n": len(targets), "knowledge_sha256": "k"}}]


class Synth(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.d)

    def write(self, name, text):
        p = os.path.join(self.d, name)
        with open(p, "w") as f:
            f.write(text)
        return p

    def ledger(self, *recs):
        return self.write("run.jsonl", "".join(json.dumps(r) + "\n" for r in recs))

    def test_auto_rule_equals_the_run_constant(self):
        with open(os.path.join(EDV0, "run", "edv0.py")) as f:
            src = f.read()
        self.assertIn('AUTO_RULE = "%s"' % C.AUTO_RULE, src)

    def test_separated_rule_equals_the_run_constant(self):
        with open(os.path.join(EDV0, "run", "synth_loop.py")) as f:
            tree = ast.parse(f.read())
        vals = [ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                and [getattr(t, "id", None) for t in n.targets] == ["SEPARATED_RULE"]]
        self.assertEqual(vals, [C.SEPARATED_RULE])

    def test_structure_source_rules(self):
        st = {"infer_structure": {"source": "staged"}}
        auto = dict(synth="auto", dev_projection="engine")
        self.assertEqual(C.synth_errors([], rs(adapter_meta=st, **auto))[0], [])
        self.assertTrue(C.synth_errors([], rs(adapter_meta={"infer_structure": {"rev": "x"}}, **auto))[0])   # devset1
        self.assertTrue(C.synth_errors([], rs(**auto))[0])                                                  # no STRUCT-0
        self.assertTrue(C.synth_errors([], rs(adapter_meta=st))[0])                                         # without auto
        self.assertTrue(C.synth_errors([("arm.json", {"adapter_meta": st})], rs(adapter_meta=st, **auto))[0])

    def test_structure_js_refused_whatever_its_value(self):
        auto = dict(synth="auto", dev_projection="engine")
        for v in (True, False, None, "x"):
            errs = C.synth_errors([], rs(adapter_meta={"infer_structure": {"source": "staged", "js": v}}, **auto))[0]
            self.assertTrue(any("infer_structure.js" in e for e in errs), v)
        errs = C.synth_errors([], rs(adapter_meta={"infer_structure": {"source": "staged"}}, structure_js=False, **auto))[0]
        self.assertTrue(any("infer_structure.js" in e for e in errs))

    def test_c2_synth_values(self):
        self.assertEqual(C.synth_errors([], rs())[0], [])
        self.assertEqual(C.synth_errors([], rs(synth="auto", dev_projection="engine",
                                               adapter_meta={"infer_structure": {"source": "staged"}}))[0], [])
        for bad in (rs(synth="first", dev_projection="engine"), rs(synth="after"), rs(synth="auto"),
                    rs(dev_projection="engine"), rs(synth="auto", dev_projection="serve")):
            self.assertTrue(C.synth_errors([], bad)[0], bad)

    def test_c2_arms_record_no_synth(self):
        e, _ = C.synth_errors([("arm.json", {"adapter_meta": {"synth": "auto"}})], rs())
        self.assertTrue(e)
        e, _ = C.synth_errors([("arm.json", {"dev_projection": "engine"})], rs())
        self.assertTrue(e)

    def check(self, r0, *recs, sha=True):
        p = self.ledger(r0, *recs)
        return C.system_ledger_errors(p, r0, C.file_sha256(p) if sha is True else sha)

    def test_c3_ledger_recompute(self):
        r0 = rs(synth="auto", dev_projection="engine")
        two = acquired(targets=("t1", "t2"))
        cases = [((synth_in(),), True), ((synth_in("after", na=None),), True), ((synth_in("after", nc=0),), True),
                 ((synth_in("first", na=3),), False), ((synth_in("after"),), False),
                 ((synth_in(flag=None),), False), ((synth_in(ids=["x"]),), False)]
        for recs, ok in cases:
            e, info = self.check(r0, *(acquired() + list(recs)))
            self.assertEqual(not e, ok, (recs, e))
        self.assertEqual(self.check(r0, *(two + [synth_in("after", nt=2)]))[0], [])
        self.assertTrue(self.check(r0, *(two + [synth_in("after", nt=1)]))[0])            # n_targets recomputed: wrong count fails
        e, _ = C.system_ledger_errors(self.ledger(rs(synth="auto"), *(acquired() + [synth_in()])), r0, "x")
        self.assertTrue(any("first record" in x for x in e))
        self.assertTrue(C.system_ledger_errors(None, r0, "x")[0])
        self.assertTrue(C.system_ledger_errors(os.path.join(self.d, "missing"), r0, "x")[0])

    def test_c3_ledger_sha_is_pinned(self):
        r0 = rs(synth="auto", dev_projection="engine")
        self.assertTrue(self.check(r0, *(acquired() + [synth_in()]), sha=None)[0])
        e, _ = self.check(r0, *(acquired() + [synth_in()]), sha="0" * 64)
        self.assertTrue(any("closure" in x for x in e), e)

    def test_c3_coverage(self):
        r0 = rs(synth="auto", dev_projection="engine")
        self.assertTrue(self.check(r0, *(acquired() + acquired("G2")) + [synth_in()])[0])   # G2 acquired, no synth_in
        self.assertTrue(self.check(r0, *(acquired() + [synth_in(), synth_in()]))[0])        # two for one gap
        self.assertTrue(self.check(r0, synth_in())[0])                                        # synth_in for a gap never acquired

    def test_c3_missing_count_key(self):
        r0 = rs(synth="auto", dev_projection="engine")
        bad = synth_in()
        del bad["payload"]["n_answered"]
        self.assertTrue(self.check(r0, *(acquired() + [bad]))[0])

    def test_c6_docs(self):
        good = self.write("decl.md", "Rule:\n  " + C.AUTO_RULE.replace(" with", "\n   with") + "\n" + C.SEPARATED_RULE)
        pre = self.write("prereg.md", "x " + C.AUTO_RULE + " y " + C.SEPARATED_RULE)
        self.assertTrue(C.auto_rule_doc_errors([good, self.write("p2.md", C.AUTO_RULE)]))
        self.assertEqual(C.auto_rule_doc_errors([good, pre]), [])
        other = self.write("other.md", C.AUTO_RULE.replace("0 staged", "no staged"))
        self.assertTrue(C.auto_rule_doc_errors([good, other]))
        self.assertTrue(C.auto_rule_doc_errors([good]))
        self.assertTrue(C.auto_rule_doc_errors(None))
        self.assertTrue(C.auto_rule_doc_errors([good, os.path.join(self.d, "missing")]))


if __name__ == "__main__":
    unittest.main()
