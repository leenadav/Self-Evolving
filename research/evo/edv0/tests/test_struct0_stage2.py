"""STRUCT-0 stage 2: the adapter's opt-in infer_structure hook (DESIGN_STRUCT0.md section 14). No Go build, no real traffic."""
import hashlib
import inspect
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from adapter.protocol import adapter as A   # noqa: E402
from structure import struct0 as S   # noqa: E402

# acquire_rules_sha256 of the b6d baseline ledger (and of main before stage 2): the off-flag sources must not move.
ACQUIRE_RULES_SHA256 = "c6efc4a33768de6eea5060dd17a13d190537213dbeda65974aacd276abd6a59c"


def _rules_sha():
    P = A.ProtocolAdapter
    return hashlib.sha256((inspect.getsource(A.length_record) + inspect.getsource(A.byte_values_record)
                           + inspect.getsource(P.traffic_knowledge) + inspect.getsource(P.acquire)
                           + inspect.getsource(P._supplied_records) + inspect.getsource(P.length_knowledge)
                           + inspect.getsource(P.gap_payloads)).encode()).hexdigest()


class Stage2(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.traffic = os.path.join(self.d, "dev.jsonl")
        with open(self.traffic, "w") as f:
            for r in S.synthetic_rows():
                f.write(json.dumps(r) + "\n")
        self.targets = os.path.join(self.d, "burned.json")
        with open(self.targets, "w") as f:
            json.dump(["PA"], f)
        with open(self.targets, "rb") as f:
            tsha = hashlib.sha256(f.read()).hexdigest()
        self.saved = (S.ALLOWED_TRAFFIC, S.BURNED_TARGETS_SHA256, os.environ.get("EVO_BURNED_TARGETS"))
        S.ALLOWED_TRAFFIC, S.BURNED_TARGETS_SHA256 = (self.traffic,), tsha
        os.environ["EVO_BURNED_TARGETS"] = self.targets

    def tearDown(self):
        S.ALLOWED_TRAFFIC, S.BURNED_TARGETS_SHA256, env = self.saved
        if env is None:
            os.environ.pop("EVO_BURNED_TARGETS", None)
        else:
            os.environ["EVO_BURNED_TARGETS"] = env

    def _adapter(self, hint, arm="R-label", on=True, transforms=False):
        ad = A.ProtocolAdapter.__new__(A.ProtocolAdapter)
        ad.m1_arm = arm
        ad.infer_structure, ad.structure_transforms = on, transforms
        ad.structure_log = {}
        ad.knowledge_hashes = {}
        ad.evidence = lambda gap: {"family_hint": hint}
        return ad

    def test_off_flag_sources_unchanged(self):
        self.assertEqual(_rules_sha(), ACQUIRE_RULES_SHA256)
        self.assertIn("infer_structure=False", inspect.getsource(A.ProtocolAdapter.__init__))

    def test_burned_target_gets_structure_records(self):
        ad = self._adapter("PA")
        recs = ad.structure_knowledge({"gap_id": "g1"})
        self.assertTrue(recs and all(r["kind"] == "structure" and r["provenance"] == "acquired" for r in recs))
        self.assertTrue(all("values" not in r["payload"] for r in recs))
        self.assertEqual(ad.structure_log["g1"]["status"], "ok")

    def test_abstains(self):
        for hint, arm, reason in (("PB", "R-label", "target not on the burned list"), ("PA", "R-none", "no supplied label"),
                                  (None, "R-label", "no supplied label")):
            ad = self._adapter(hint, arm)
            recs = ad.structure_knowledge({"gap_id": "g"})
            self.assertEqual([r["kind"] for r in recs], ["structure_abstain"])
            self.assertTrue(recs[0]["payload"]["reason"].startswith(reason), recs[0]["payload"])

    def test_wrong_digest_and_disallowed_traffic_abstain(self):
        S.BURNED_TARGETS_SHA256 = "0" * 64
        self.assertEqual(self._adapter("PA").structure_knowledge({"gap_id": "g"})[0]["payload"]["reason"],
                         "burned target list digest mismatch")
        S.BURNED_TARGETS_SHA256 = self.saved[1]
        with open(self.targets, "rb") as f:
            S.BURNED_TARGETS_SHA256 = hashlib.sha256(f.read()).hexdigest()
        S.ALLOWED_TRAFFIC = ("/nonexistent/edv0/dev_traffic/traffic_dev.jsonl",)
        r = self._adapter("PA").structure_knowledge({"gap_id": "g"})[0]
        self.assertEqual(r["kind"], "structure_abstain")

    def test_transforms_flag_restores_global(self):
        S.OPTIONS["transforms"] = False
        self._adapter("PA", transforms=True).structure_knowledge({"gap_id": "g"})
        self.assertFalse(S.OPTIONS["transforms"])

    def test_js_flag_set_only_when_on_and_restored(self):
        seen, real = [], S.structure_clusters
        S.structure_clusters = lambda *a, **k: (seen.append(dict(S.OPTIONS)), real(*a, **k))[1]
        try:
            S.OPTIONS["js"] = False
            off = self._adapter("PA", transforms=True)
            off.structure_knowledge({"gap_id": "g"})
            on = self._adapter("PA", transforms=True)
            on.structure_js = True
            on.structure_knowledge({"gap_id": "g"})
        finally:
            S.structure_clusters = real
        self.assertEqual([(o["transforms"], o["js"]) for o in seen], [(True, False), (True, True)])
        self.assertFalse(S.OPTIONS["js"])
        self.assertFalse(hasattr(off, "structure_js"))   # off: no attribute, so run_meta has no js key
        for ad in (off, on):
            ad._run_meta = lambda: {"tree_id": "t"}
        self.assertNotIn("js", off.run_meta()["infer_structure"])
        self.assertIs(on.run_meta()["infer_structure"]["js"], True)

    def test_js_compiler_import_is_outside_the_audit(self):
        import importlib
        sys.modules.pop("compile", None)   # a fresh import, as in a new loop process
        S.OPTIONS["js"] = False
        ad = self._adapter("PA", transforms=True)
        ad.structure_js = True
        seen = []
        real = S.structure_clusters
        def spy(*a, **k):
            seen.append("compile" in sys.modules)
            return real(*a, **k)
        S.structure_clusters = spy
        try:
            ad.structure_knowledge({"gap_id": "g"})
        finally:
            S.structure_clusters = real
        self.assertEqual(seen, [True])
        importlib.invalidate_caches()

    def test_js_needs_transforms(self):
        with self.assertRaises(ValueError) as cm:
            A.ProtocolAdapter("/nonexistent", "/nonexistent", [], infer_structure=True, structure_js=True)
        self.assertIn("structure_js needs structure_transforms", str(cm.exception))

    def test_dev_run_refuses_js_without_transforms_and_in_counted(self):
        from run import dev_run as DR
        base = ["dev_run", "--work", os.path.join(self.d, "w"), "--traffic", "x", "--holdout", "y", "--cand-cap", "5",
                "--infer-structure", "--structure-js"]
        counted = ["--structure-transforms", "--gate", "isolated", "--synth", "auto", "--dev-projection", "engine",
                   "--structure-source", "staged"]
        for extra, want in (([], "needs --structure-transforms"), (counted, "refused in a counted setting")):
            saved = sys.argv
            sys.argv = base + extra
            try:
                with self.assertRaises(SystemExit) as cm:
                    DR.main()
            finally:
                sys.argv = saved
            self.assertIn(want, str(cm.exception.code))

    def test_value_builders_ignore_stage2_records(self):
        from run import operators as OP
        recs = self._adapter("PA").structure_knowledge({"gap_id": "g"})
        self.assertEqual(OP.knowledge_values(recs), [])
        self.assertEqual(OP.byte_values(recs), {})

    def test_learner_uid_refused(self):
        """KH on #493 condition 1: the hook refuses to start under the isolated gate's learner uid (counted learner namespace)."""
        real = A.os.getuid
        A.os.getuid = lambda: A.STRUCTURE_REFUSED_UID
        try:
            with self.assertRaises(ValueError) as cm:
                A.ProtocolAdapter("/nonexistent", "/nonexistent", [], infer_structure=True)
            self.assertIn("learner uid", str(cm.exception))
        finally:
            A.os.getuid = real
        import re
        sup = os.path.join(os.path.dirname(os.path.dirname(HERE)), "gate", "supervisor.py")
        with open(sup) as f:
            m = re.search(r"^GATE_UID, LEARNER_UID, CAND_UID = (\d+), (\d+), (\d+)$", f.read(), re.M)
        self.assertIsNotNone(m)
        self.assertEqual(int(m.group(2)), A.STRUCTURE_REFUSED_UID)

    def _meta(self, on):
        ad = self._adapter("PA", on=on)
        ad._run_meta = lambda: {"tree_id": "t", "m1_arm": "R-label", "work": "/scratch/w1/adapter"}
        if on:
            ad.structure_knowledge({"gap_id": "g1"})
        return ad.run_meta()

    def test_run_meta_and_ledger_norm_differ_only_in_infer_structure(self):
        """KH on #493 condition 2: ledger_norm KEEPS run_meta.infer_structure (by_gap with messages_sha256 included), deliberately,
        so a flag-on ledger never normalises to b6d; with that one key removed, the flag-on run_start equals the flag-off one."""
        from dev_gaps import ledger_norm as LN
        off, on = self._meta(False), self._meta(True)
        self.assertNotIn("infer_structure", off)
        self.assertEqual({k: v for k, v in on.items() if k != "infer_structure"}, off)

        def rec(meta):
            return {"kind": "verification", "payload": {"stage": "run_start", "wall_t": 1.0, "adapter_meta": meta}}
        dropped = {}
        n_on, n_off = LN.norm(rec(on), "/scratch/w1", dropped), LN.norm(rec(off), "/scratch/w1")
        isx = n_on["payload"]["adapter_meta"]["infer_structure"]
        self.assertEqual(isx, json.loads(json.dumps(on["infer_structure"])))          # kept whole, nothing dropped inside
        self.assertEqual(isx["by_gap"]["g1"]["messages_sha256"], on["infer_structure"]["by_gap"]["g1"]["messages_sha256"])
        self.assertEqual(set(dropped), {"wall_t"})
        self.assertNotEqual(n_on, n_off)
        del n_on["payload"]["adapter_meta"]["infer_structure"]
        self.assertEqual(n_on, n_off)


if __name__ == "__main__":
    unittest.main()
