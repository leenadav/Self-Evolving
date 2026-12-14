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

    def test_value_builders_ignore_stage2_records(self):
        from run import operators as OP
        recs = self._adapter("PA").structure_knowledge({"gap_id": "g"})
        self.assertEqual(OP.knowledge_values(recs), [])
        self.assertEqual(OP.byte_values(recs), {})


if __name__ == "__main__":
    unittest.main()
