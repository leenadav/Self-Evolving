import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from core import checker as C, loop as L, observe as O, store as S   # noqa: E402


def art(i="a1", kind="rule", origin="acquired", **kw):
    a = {"id": i, "kind": kind, "payload": {"magic": "SSH-"}, "origin": origin, "provenance": "gap g-ssh, observed traffic",
         "applicability": {"predicate": "msg starts with magic", "checker_id": "prefix-v1"},
         "evidence": {"dev": ["SSH-2.0-a"], "counterexamples": []},
         "interface_version": {"detector_commit": "abc123", "ruleset_hash": "r1"},
         "acquisition_cost": 8, "application_cost": 1, "benefit": {"baseline": "no-store", "value": 0.4}, "fallback": "unknown"}
    a.update(kw)
    return a


class Artifact(unittest.TestCase):
    def setUp(self):
        self.st = S.Store(os.path.join(tempfile.mkdtemp(), "l.jsonl"))

    def test_minimum_artifact_accepted_and_nothing_more(self):
        r = self.st.append_artifact(art())
        self.assertEqual(r["provenance"], "acquired")
        for kind in S.ARTIFACT_KINDS:
            S.validate_artifact(art(kind=kind))
        bad = [art(kind="note"), art(origin="invented"), art(extra=1), art(benefit={"baseline": "", "value": 1}),
               art(acquisition_cost=-1), art(applicability={"predicate": "p"}), art(evidence={"dev": [], "counterexamples": "x"})]
        for b in bad:
            with self.assertRaises(S.StoreError):
                S.validate_artifact(b)
        missing = art(); del missing["fallback"]
        with self.assertRaises(S.StoreError):
            S.validate_artifact(missing)


class Checker(unittest.TestCase):
    def test_unknown_never_authorizes(self):
        self.assertTrue(C.authorizes("VALID"))
        for v in ("INVALID", "UNKNOWN", "valid", None, "", "OK"):
            self.assertFalse(C.authorizes(v))
        self.assertEqual(C.combine(["VALID", "VALID"]), "VALID")
        self.assertEqual(C.combine(["VALID", "UNKNOWN"]), "UNKNOWN")
        self.assertEqual(C.combine(["UNKNOWN", "INVALID"]), "INVALID")
        self.assertEqual(C.combine([]), "UNKNOWN")
        self.assertEqual(C.combine(["VALID", "maybe"]), "UNKNOWN")


GAP = {"id": "g1"}


def run(verify, witnesses=(), rerun=None, on_unknown=None):
    st = S.Store(os.path.join(tempfile.mkdtemp(), "l.jsonl"))
    for w in witnesses:
        st.append_artifact(art(i=w, kind="failure_witness"))
    lp = L.Loop(st, lambda g: {"n_samples": 20, "has_structure": True, "spec_supports": True}, lambda g: {"c": 1}, verify,
                rerun=rerun, on_unknown=on_unknown, make_artifact=lambda g, c, r: art(i="new-" + g["id"]))
    lp.submit(GAP)
    return st, lp.run()[0]


class LoopVerdicts(unittest.TestCase):
    def test_unknown_writes_no_knowledge_and_records_the_action(self):
        st, res = run(lambda g, c: {"verdict": "UNKNOWN", "trace": {}}, on_unknown=lambda g, c: "more_evidence")
        self.assertFalse(res["accepted"])
        recs = st.read()
        self.assertFalse(any(r["kind"] == "knowledge" for r in recs))
        self.assertEqual([r["payload"]["action"] for r in recs if r["payload"].get("stage") == "unknown"], ["more_evidence"])
        _, res2 = run(lambda g, c: {"verdict": "UNKNOWN", "trace": {}}, on_unknown=lambda g, c: "ship-it")
        self.assertFalse(res2["accepted"])        # an action outside the allowed set becomes abstain, never an authorization

    def test_valid_writes_the_artifact_and_invalid_does_not(self):
        st, res = run(lambda g, c: {"verdict": "VALID", "trace": {}})
        self.assertTrue(res["accepted"]); self.assertEqual(L.replay(st.path)["knowledge"]["new-g1"]["id"], "new-g1")
        st2, res2 = run(lambda g, c: {"verdict": "INVALID", "trace": {}})
        self.assertFalse(res2["accepted"]); self.assertFalse(any(r["kind"] == "knowledge" for r in st2.read()))

    def test_stored_failure_witnesses_are_rerun_before_the_dev_evidence(self):
        calls = []

        def verify(g, c):
            calls.append("verify"); return {"verdict": "VALID", "trace": {}}

        def rerun(w, c):
            calls.append("witness:" + w["id"]); return "INVALID" if w["id"] == "w-bad" else "VALID"
        st, res = run(verify, witnesses=("w-ok", "w-bad"), rerun=rerun)
        self.assertEqual(calls, ["witness:w-ok", "witness:w-bad"])      # verify never ran: the stored counterexample already failed it
        self.assertFalse(res["accepted"]); self.assertEqual(res["verdict"], "INVALID")
        calls[:] = []
        st, res = run(verify, witnesses=("w-ok",), rerun=rerun)
        self.assertEqual(calls, ["witness:w-ok", "verify"]); self.assertTrue(res["accepted"])
        st, res = run(verify, witnesses=("w-ok",), rerun=lambda w, c: "UNKNOWN")
        self.assertFalse(res["accepted"])                                 # an UNKNOWN witness never authorizes


class Observe(unittest.TestCase):
    def test_probabilities_order_but_never_eliminate(self):
        cands = list("abcdef")
        out = O.order_candidates(cands, {"a": 0.0, "b": 0.9, "c": 0.0, "d": 0.5, "e": 0.0, "f": 0.0}.get)
        self.assertEqual(out[:2], ["b", "d"]); self.assertEqual(sorted(out), sorted(cands))
        self.assertEqual(O.order_candidates(cands, lambda c: 0.0), cands)    # all-zero scores: original order, nothing dropped

    def test_fixed_boundary_share_beside_uncertain_picks(self):
        pool = ["len0", "len1", "len64k", "newframe-a", "newframe-b", "lineage-x", "lineage-y", "lineage-z"]
        unc = ["u%d" % i for i in range(40)]
        plan = O.plan_observations(20, unc, pool, "s1")
        self.assertEqual(len(plan), 20)
        self.assertEqual(sum(1 for s, _ in plan if s == "boundary"), 5)      # round(0.25 * 20), whatever the uncertainty scores say
        self.assertEqual([x for s, x in plan if s == "uncertain"], unc[:15])
        self.assertEqual(plan, O.plan_observations(20, unc, pool, "s1"))     # deterministic
        self.assertEqual(sum(1 for s, _ in O.plan_observations(20, [], pool, "s1") if s == "boundary"), len(pool))   # a short uncertain list does not drop the boundary items
        self.assertEqual(sum(1 for s, _ in O.plan_observations(20, unc, [], "s1") if s == "boundary"), 0)


if __name__ == "__main__":
    unittest.main()
