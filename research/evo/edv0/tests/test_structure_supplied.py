"""--structure-traffic / --structure-targets (dev-only, PI 15 Dec): STRUCT-0 reads a SUPPLIED traffic copy and target list, each
only at its declared sha256 (token-labelled VS-1). Unset = dev set 1 and the burned list, unchanged."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
from adapter.protocol import adapter as A   # noqa: E402
from structure import struct0 as S   # noqa: E402
import test_struct0_stage2 as T2   # noqa: E402


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


class Supplied(unittest.TestCase):
    setUp = T2.Stage2.setUp
    tearDown = T2.Stage2.tearDown
    _adapter = T2.Stage2._adapter

    def token_files(self):
        tr = os.path.join(self.d, "dev_tok.jsonl")
        with open(tr, "w") as f:
            for r in S.synthetic_rows():
                f.write(json.dumps(dict(r, label="tok-1" if r["label"] == "PA" else r["label"])) + "\n")
        tg = os.path.join(self.d, "tokens.json")
        with open(tg, "w") as f:
            json.dump(["tok-1"], f)
        return tr, tg

    def test_token_target_reads_the_supplied_copy(self):
        tr, tg = self.token_files()
        ad = self._adapter("tok-1")
        self.assertEqual(ad.structure_knowledge({"gap_id": "g"})[0]["payload"]["reason"], "target not on the burned list")
        ad.structure_traffic, ad.structure_targets = (tr, sha(tr)), (tg, sha(tg))
        recs = ad.structure_knowledge({"gap_id": "g1"})
        self.assertTrue(recs and all(r["kind"] == "structure" for r in recs))
        self.assertTrue(all(r["payload"]["target"] == "tok-1" for r in recs))
        plain = self._adapter("PA").structure_knowledge({"gap_id": "g2"})   # same rows under the real label: same structure
        strip = lambda rs: [json.dumps(dict(r["payload"], target=None), sort_keys=True) for r in rs]   # noqa: E731
        self.assertEqual(strip(recs), strip(plain))

    def test_wrong_sha_abstains(self):
        tr, tg = self.token_files()
        ad = self._adapter("tok-1")
        ad.structure_traffic, ad.structure_targets = (tr, "0" * 64), (tg, sha(tg))
        self.assertIn("hashes to", ad.structure_knowledge({"gap_id": "g"})[0]["payload"]["reason"])
        ad.structure_traffic, ad.structure_targets = (tr, sha(tr)), (tg, "0" * 64)
        self.assertEqual(ad.structure_knowledge({"gap_id": "g"})[0]["payload"]["reason"], "supplied target list digest mismatch")
        ad.structure_targets = (tg, sha(tg))
        self.assertEqual(self._adapter("PA").structure_knowledge({"gap_id": "g"})[0]["kind"], "structure")   # unset: unchanged

    def test_constructor_checks(self):
        tr, tg = self.token_files()
        with self.assertRaises(ValueError):
            A.ProtocolAdapter.__init__(A.ProtocolAdapter.__new__(A.ProtocolAdapter), self.d, os.path.join(self.d, "w"), [tr],
                                       structure_traffic=(tr, sha(tr)))
        self.assertRaises(S.Refused, S.load_rows_supplied, tr, "0" * 64)
        self.assertEqual(len(S.load_rows_supplied(tr, sha(tr))), len(S.synthetic_rows()))

    def test_cli_refusals(self):
        def run(*extra):
            t = tempfile.mkdtemp()
            r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "run", "dev_run.py"), "--work", os.path.join(t, "w"),
                                "--traffic", os.devnull, "--holdout", os.devnull, "--cand-cap", "1"] + list(extra),
                               capture_output=True, text=True, timeout=120)
            return r.returncode, (r.stdout + r.stderr).strip().splitlines()[-1]
        rc, last = run("--structure-traffic", os.devnull)
        self.assertTrue(rc and "go together" in last, last)
        rc, last = run("--structure-targets", os.devnull, "--structure-targets-sha", "x")
        self.assertTrue(rc and "needs --infer-structure" in last, last)
        rc, last = run("--infer-structure", "--gate", "isolated", "--structure-traffic", os.devnull, "--structure-traffic-sha", "x")
        self.assertTrue(rc and "refused in a counted setting" in last, last)


if __name__ == "__main__":
    unittest.main()
