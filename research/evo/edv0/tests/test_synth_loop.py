"""SYNTH-1 in the loop (--synth): synthetic structure records -> compiled diffs on the shared compiler's toy tree; code-only compile and nopack
refusal; flag off byte-identical; counted (isolated-gate) refusal; candidates enter the loop's list in the declared place."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from core import store as S   # noqa: E402
from run import edv0 as E   # noqa: E402
from run import synth_loop as SL   # noqa: E402
import test_candidate_hook as TH   # noqa: E402
import test_edv0_run as TR   # noqa: E402


def srec(target, conj, cluster=None, transport=("udp",)):
    return {"schema": "structure/1", "target": target, "n_pos": 8, "n_neg": 50, "transport": list(transport),
            "length": {"min": 6, "max": 40, "values": None}, "positions": [], "length_fields": [], "ascii": None,
            "const_runs": [], "conjunction": conj, "cluster": cluster}


CONJ = [{"pred": "transport", "values": ["udp"], "removes": 10, "neg_left": 40},
        {"pred": "const", "offset": 0, "values": [0xa5], "removes": 38, "neg_left": 2},
        {"pred": "length_field", "offset": 1, "width": 2, "order": "little", "adjust": 0, "removes": 2, "neg_left": 0}]


def know(*recs):
    return [{"kind": "length_record", "payload": {"values": [7]}, "provenance": "acquired"}] + [
        {"kind": "structure", "payload": r, "provenance": "acquired", "source": "struct0"} for r in recs]


class Toy(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp()
        SL.P1._toy_tree(self.t)

    def tearDown(self):
        shutil.rmtree(self.t, ignore_errors=True)

    def text(self, rel):
        with open(os.path.join(self.t, rel)) as f:
            return f.read()

    def test_label_in_catalog_gives_a_diff_that_reproduces_the_compile(self):
        cands, log = SL.candidates(self.text, know(srec("known", CONJ)))
        self.assertTrue(cands)
        self.assertEqual(log["refused"], [])
        c = cands[0]
        self.assertEqual(c["template"], "synth")
        self.assertTrue(c["candidate_id"].startswith("s"))
        self.assertNotIn(SL.P1.PACK, c["diff"])
        self.assertNotIn(SL.P1.CATALOG, c["diff"])
        # the diff applied to a fresh toy tree equals the compiler's own output on that tree
        a, b = tempfile.mkdtemp(), tempfile.mkdtemp()
        try:
            SL.P1._toy_tree(a)
            SL.P1._toy_tree(b)
            SL.P1.apply(b, [SL.SY.to_profile("known", SL.SY.candidate_list([srec("known", CONJ)], [])[0])[0]])
            r = subprocess.run(["git", "apply", "--unsafe-paths", "-"], input=c["diff"], cwd=a, capture_output=True, text=True,
                               env={"PATH": "/usr/bin:/bin", "GIT_CEILING_DIRECTORIES": os.path.dirname(a), "HOME": a})
            self.assertEqual(r.returncode, 0, r.stderr)
            for rel in (SL.P1.FRAMED, SL.P1.HOOK, SL.P1.HOOKS["udp"][0]):
                with open(os.path.join(a, rel)) as f1, open(os.path.join(b, rel)) as f2:
                    self.assertEqual(f1.read(), f2.read(), rel)
        finally:
            shutil.rmtree(a, ignore_errors=True)
            shutil.rmtree(b, ignore_errors=True)

    def test_label_missing_from_catalog_compiles_code_only(self):
        cands, log = SL.candidates(self.text, know(srec("newlabel", CONJ)))
        self.assertTrue(cands)
        self.assertEqual(log["refused"], [])
        for c in cands:
            self.assertNotIn("pack.json", c["diff"])
            self.assertNotIn("catalog.json", c["diff"])
        self.assertNotIn("newlabel", self.text(SL.P1.CATALOG))

    def test_a_compile_touching_pack_or_catalog_is_refused(self):
        real = SL.P1.apply

        def leaky(tree, profiles, catalog=True):
            return real(tree, profiles, catalog=True)   # as if code-only were ignored: writes pack + catalog, "touched" omits them
        SL.P1.apply = leaky
        try:
            cands, log = SL.candidates(self.text, know(srec("newlabel", CONJ)))
        finally:
            SL.P1.apply = real
        self.assertEqual(cands, [])
        self.assertTrue(log["refused"])
        self.assertTrue(all(r["why"].startswith("nopack") for r in log["refused"]))

    def test_not_separated_records_are_skipped(self):
        bad = dict(srec("t-udp", CONJ), separated=False, neg_fp=3)
        c, log = SL.candidates(self.text, know(bad))
        self.assertEqual(c, [])
        self.assertTrue(log["abstain"].startswith("every structure record reports separated false"))
        self.assertEqual(log["skipped_not_separated"], [{"cluster": False, "neg_fp": 3, "n_neg": 50, "n_pos": 8}])
        ok = dict(srec("t-udp", CONJ), separated=True)
        c2, log2 = SL.candidates(self.text, know(ok))
        c3, log3 = SL.candidates(self.text, know(srec("t-udp", CONJ)))   # field absent: kept, as before
        self.assertEqual([x["diff"] for x in c2], [x["diff"] for x in c3])
        self.assertTrue(c2)
        self.assertNotIn("skipped_not_separated", log2)
        c4, log4 = SL.candidates(self.text, know(ok, dict(srec("t-udp", CONJ, cluster=1), separated=False, neg_fp=1)))
        self.assertEqual(len(log4["skipped_not_separated"]), 1)
        self.assertIsNone(log4["abstain"])

    def test_no_structure_records_abstains(self):
        cands, log = SL.candidates(self.text, know())
        self.assertEqual(cands, [])
        self.assertIn("infer-structure", log["abstain"])

    def test_two_targets_abstain(self):
        cands, log = SL.candidates(self.text, know(srec("known", CONJ), srec("other", CONJ, cluster={"by": "offset"})))
        self.assertEqual(cands, [])
        self.assertIn("2 targets", log["abstain"])

    def test_tree_is_not_modified(self):
        before = {rel: self.text(rel) for rel in SL.FILES if os.path.exists(os.path.join(self.t, rel))}
        SL.candidates(self.text, know(srec("known", CONJ)))
        self.assertEqual(before, {rel: self.text(rel) for rel in before})
        self.assertFalse(os.path.exists(os.path.join(self.t, SL.P1.FRAMED)))


class InTheLoop(unittest.TestCase):
    setUp = TR.EDv0Toy.setUp
    _run = TH.CandidateHook._run

    def test_flag_off_is_identical_to_no_argument(self):
        _, plain = self._run()
        _, off = self._run(synth="off")
        self.assertEqual(plain, off)
        rs = [p for p in off if p.get("stage") == "run_start"][0]
        self.assertNotIn("synth", rs)
        self.assertFalse([p for p in off if p.get("stage") == "synth_in"])

    def test_on_without_structure_only_adds_records(self):
        _, plain = self._run()
        for order in ("after", "first"):
            _, on = self._run(synth=order)
            rs = [p for p in on if p.get("stage") == "run_start"][0]
            self.assertEqual(rs.pop("synth"), order)
            ins = [p for p in on if p.get("stage") == "synth_in"]
            self.assertTrue(ins)
            self.assertTrue(all(p["candidates"] == 0 and p["abstain"] for p in ins))
            self.assertEqual(plain, [p for p in on if p.get("stage") != "synth_in"])

    def test_bad_value_and_counted_gate_refused(self):
        with self.assertRaises(ValueError):
            E.Run(self.ad, self.gate, self.log, cand_cap=40, synth="yes")

        class Isolated(object):
            timeout_s = 60
        with self.assertRaises(ValueError):
            E.Run(self.ad, Isolated(), self.log, cand_cap=40, synth="after")

    def test_order(self):
        self.setUp()
        run = E.Run(self.ad, self.gate, self.log, cand_cap=40, synth="first")
        fake = [{"candidate_id": "s1", "diff": "D1", "template": "synth", "meta": {}}]
        orig = SL.candidates
        SL.candidates = lambda ft, kn, cap=6: (list(fake), {"records": 1, "candidates": 1, "refused": [], "abstain": None})
        try:
            loop = [{"candidate_id": "o1", "diff": "D0", "template": "x"}]
            self.assertEqual([c["candidate_id"] for c in run.synth_candidates({"id": "g"}, [], loop)], ["s1", "o1"])
            run.synth = "after"
            self.assertEqual([c["candidate_id"] for c in run.synth_candidates({"id": "g"}, [], loop)], ["o1", "s1"])
            dup = [{"candidate_id": "o9", "diff": "D1", "template": "x"}]
            self.assertEqual([c["candidate_id"] for c in run.synth_candidates({"id": "g"}, [], dup)], ["o9"])
        finally:
            SL.candidates = orig
        recs = [r["payload"] for r in S.read_records(self.log) if r["payload"].get("stage") == "synth_in"]
        self.assertEqual(recs[-1]["candidate_ids"], [])

    def test_order_survives_the_loop_ordering(self):
        """'first' must stay first and 'after' last in the gap's order record (the loop's ranking key used to put synth near the end)."""
        orig = SL.candidates
        def fake(ft, kn, cap=6):   # a harmless toy edit (one extra space), built on the current toy adapter
            d = self.ad.apply_text_edit("detect.go", "b[1] == 0x02 {", "b[1] == 0x02  {")
            if d is None:   # this gap's tree no longer has the line: no synth candidate here
                return [], {"records": 1, "candidates": 0, "refused": [], "abstain": "no line"}
            return [{"candidate_id": "s_fake", "template": "synth", "meta": {}, "diff": d}], {"records": 1, "candidates": 1, "refused": [], "abstain": None}
        SL.candidates = fake
        try:
            for order, pos in (("first", 0), ("after", -1)):
                _, recs = self._run(synth=order)
                orders = [p["order"] for p in recs if p.get("stage") == "order" and any(x[0] == "s_fake" for x in p["order"])]
                self.assertTrue(orders)
                for o in orders:
                    self.assertEqual(o[pos][0], "s_fake", order)
        finally:
            SL.candidates = orig

    def test_auto_rule(self):
        self.setUp()
        run = E.Run(self.ad, self.gate, self.log, cand_cap=40, synth="auto")
        kn = [{"kind": "structure", "payload": {"target": "t1"}}]
        run._target_answered = lambda t: 0
        self.assertEqual(run.synth_order(kn, 2)[0], "first")
        run._target_answered = lambda t: 3
        self.assertEqual(run.synth_order(kn, 2), ("after", "auto: anchor answers 3 staged dev rows with the target"))
        run._target_answered = lambda t: None
        self.assertEqual(run.synth_order(kn, 2)[0], "after")
        run._target_answered = lambda t: 0
        self.assertEqual(run.synth_order(kn, 0)[0], "after")                       # no synthesis candidate
        self.assertEqual(run.synth_order([], 2)[0], "after")                       # no structure record
        two = kn + [{"kind": "structure", "payload": {"target": "t2"}}]
        self.assertEqual(run.synth_order(two, 2)[0], "after")                      # two targets
        run.synth = "first"
        self.assertEqual(run.synth_order([], 0), ("first", "flag"))

    def test_auto_target_answered_reads_the_anchor_projection(self):
        self.setUp()
        run = E.Run(self.ad, self.gate, self.log, cand_cap=40, synth="auto")
        self.assertIsNone(run._target_answered("t1"))                               # the toy adapter has no projections
        self.ad.current_build = lambda: "anchor"
        self.ad.projections = lambda art, **kw: {"a": "identified t1/2", "b": "identified t10", "c": "!unknown", "d": "identified t1"}
        self.assertEqual(run._target_answered("t1"), 2)
        self.assertEqual(run._target_answered("t9"), 0)

    def test_auto_records_order_and_reason(self):
        orig = SL.candidates

        def fake(ft, kn, cap=6):
            d = self.ad.apply_text_edit("detect.go", "b[1] == 0x02 {", "b[1] == 0x02  {")
            if d is None:
                return [], {"records": 0, "candidates": 0, "refused": [], "abstain": "no line"}
            return [{"candidate_id": "s_fake", "template": "synth", "meta": {}, "diff": d}], {"records": 1, "candidates": 1, "refused": [], "abstain": None}
        SL.candidates = fake
        try:
            _, recs = self._run(synth="auto")
        finally:
            SL.candidates = orig
        self.assertEqual([p for p in recs if p.get("stage") == "run_start"][0]["synth"], "auto")
        ins = [p for p in recs if p.get("stage") == "synth_in"]
        self.assertTrue(ins)
        for p in ins:   # the toy has no structure records and no projections: auto resolves to after, with its reason
            self.assertEqual((p["synth_flag"], p["order"]), ("auto", "after"))
            self.assertTrue(p["order_reason"].startswith("auto: "))
        for o in [p["order"] for p in recs if p.get("stage") == "order" and any(x[0] == "s_fake" for x in p["order"])]:
            self.assertEqual(o[-1][0], "s_fake")

    def test_bad_auto_and_counted_gate(self):
        class Isolated(object):
            timeout_s = 60
        with self.assertRaises(ValueError):
            E.Run(self.ad, Isolated(), self.log, cand_cap=40, synth="auto")


if __name__ == "__main__":
    unittest.main()
