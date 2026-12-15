"""--structure-source staged (PI 15 Dec): STRUCT-0 reads this run's own staged dev rows and their supplied labels (e.g. a
token-labelled --traffic), with no burned-list check. Default devset1 = unchanged."""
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
from adapter.protocol import frames as FR   # noqa: E402
from structure import struct0 as S   # noqa: E402
import test_struct0_stage2 as T2   # noqa: E402


class Staged(unittest.TestCase):
    setUp = T2.Stage2.setUp
    tearDown = T2.Stage2.tearDown
    _adapter = T2.Stage2._adapter

    def staged(self, hint, relabel=None):
        """An adapter whose staged inputs are the synthetic rows (labels in projection form, as the adapter stages them)."""
        ad = self._adapter(hint)
        ad.structure_source = "staged"
        meta, blobs = [], {}
        for i, r in enumerate(S.synthetic_rows()):
            lab = relabel.get(r["label"], r["label"]) if relabel else r["label"]
            recs = [(d, bytes.fromhex(h)) for d, h in r["records"]] if r.get("records") else [("C", bytes.fromhex(r["hex"]))]
            blobs["i%d" % i] = FR.encode(r["transport"], recs)
            meta.append({"input_id": "i%d" % i, "label": lab if lab.startswith("!") else "identified " + lab})
        meta.append({"input_id": "nolabel", "label": None})
        blobs["nolabel"] = FR.encode("udp", [("C", b"x")])
        ad.stage_dir = os.path.join(tempfile.mkdtemp(dir=self.d), "stage")   # real files: the read audit sees real opens
        os.makedirs(os.path.join(ad.stage_dir, "inputs"))
        for k, b in blobs.items():
            with open(os.path.join(ad.stage_dir, "inputs", k + ".bin"), "wb") as f:
                f.write(b)
        ad.meta = meta
        return ad

    def test_token_label_gets_the_same_structure(self):
        tok = self.staged("tok-1", {"PA": "tok-1"})
        recs = tok.structure_knowledge({"gap_id": "g1"})
        self.assertTrue(recs and all(r["kind"] == "structure" and r["payload"]["target"] == "tok-1" for r in recs))
        plain = self._adapter("PA").structure_knowledge({"gap_id": "g2"})   # devset1 mode, real label: same structure
        strip = lambda rs: [json.dumps(dict(r["payload"], target=None), sort_keys=True) for r in rs]   # noqa: E731
        self.assertEqual(strip(recs), strip(plain))
        log = tok.structure_log["g1"]
        self.assertEqual((log["source"], log["n_rows_read"]), ("staged", len(S.synthetic_rows())))
        self.assertEqual(log["rows_read_messages_sha256"], S.messages_sha(S.synthetic_rows()))
        self.assertEqual(log["n_rows_left_out"], 1)   # the unlabelled input
        rows = [dict(r, label="tok-1" if r["label"] == "PA" else r["label"]) for r in S.synthetic_rows()]
        lines = sorted("%s:%s:%s" % (r["transport"], S.message(r).hex(), r["label"]) for r in rows)
        self.assertEqual(log["rows_read_labelled_sha256"], hashlib.sha256("\n".join(lines).encode()).hexdigest())

    def test_target_without_rows_abstains_and_default_is_unchanged(self):
        ad = self.staged("tok-9")
        self.assertEqual(ad.structure_knowledge({"gap_id": "g"})[0]["payload"]["reason"], "target has no staged dev row")
        self.assertEqual((ad.structure_log["g"]["status"], ad.structure_log["g"]["n_rows_read"]), ("abstain", len(S.synthetic_rows())))
        self.assertEqual(self._adapter("tok-1").structure_knowledge({"gap_id": "g"})[0]["payload"]["reason"], "target not on the burned list")
        self.assertNotIn("structure_source", self._adapter("PA").__dict__)

    def test_constructor_checks(self):
        ad = A.ProtocolAdapter.__new__(A.ProtocolAdapter)
        with self.assertRaises(ValueError):
            A.ProtocolAdapter.__init__(ad, self.d, os.path.join(self.d, "w"), [self.traffic], structure_source="other")
        with self.assertRaises(ValueError):
            A.ProtocolAdapter.__init__(ad, self.d, os.path.join(self.d, "w"), [self.traffic], structure_source="staged")

    # ---- KH Q-a conditions (15 Dec) -------------------------------------------------------------------------------------
    def test_kh2_reads_come_from_the_audit_and_stay_in_stage(self):
        ad = self.staged("tok-1", {"PA": "tok-1"})
        with A.ReadAudit() as outer:
            ad.structure_knowledge({"gap_id": "g1"})
        log = ad.structure_log["g1"]
        n_labelled = sum(1 for m in ad.meta if m.get("label"))
        self.assertEqual((log["status"], log["reads_outside_stage"], log["reads_in_stage"]), ("ok", 0, n_labelled))
        self.assertNotIn(os.path.abspath(self.traffic), outer.paths)        # KH (3): dev set 1 (the allowlisted file) never opened
        self.assertNotIn(os.path.abspath(self.targets), outer.paths)        # and no burned-list lookup

    def test_kh2_positive_control_read_outside_stage_is_caught(self):
        ad = self.staged("tok-1", {"PA": "tok-1"})
        rows_fn = ad.staged_structure_rows

        def sneaky():
            with open(self.traffic) as f:   # a data read outside stage/, hidden inside the reading step
                f.read()
            return rows_fn()
        ad.staged_structure_rows = sneaky
        recs = ad.structure_knowledge({"gap_id": "g1"})
        self.assertIn("outside stage/", recs[0]["payload"]["reason"])
        self.assertEqual(ad.structure_log["g1"]["reads_outside_stage"], 1)

    def test_kh2_positive_control_inference_step(self):
        ad = self.staged("tok-1", {"PA": "tok-1"})
        orig = S.structure_clusters

        def sneaky(rows, target, cv=False):
            with open(self.traffic) as f:
                f.read()
            return orig(rows, target, cv=cv)
        S.structure_clusters = sneaky
        try:
            recs = ad.structure_knowledge({"gap_id": "g1"})
        finally:
            S.structure_clusters = orig
        self.assertIn("inference opened 1 path", recs[0]["payload"]["reason"])

    def test_kh2_symlinks_are_judged_by_their_target(self):
        real = os.path.join(tempfile.mkdtemp(dir=self.d), "stage")
        os.makedirs(os.path.join(real, "inputs"))
        with open(os.path.join(real, "inputs", "a.bin"), "wb") as f:
            f.write(b"x")
        link = os.path.join(self.d, "stage_link")
        os.symlink(real, link)
        os.symlink(self.traffic, os.path.join(real, "inputs", "b.bin"))   # inside stage/, pointing outside
        with A.ReadAudit() as au:
            for n in ("a.bin", "b.bin"):
                with open(os.path.join(link, "inputs", n), "rb") as f:
                    f.read()
        in_stage, code, outside = A.classify_reads(au.paths, link)
        self.assertEqual((in_stage, outside), ([os.path.join("inputs", "a.bin")], [os.path.realpath(self.traffic)]))

    def test_kh3_missing_staged_input_refuses_without_fallback(self):
        ad = self.staged("tok-1", {"PA": "tok-1"})
        os.remove(os.path.join(ad.stage_dir, "inputs", "i0.bin"))
        with A.ReadAudit() as outer:
            recs = ad.structure_knowledge({"gap_id": "g1"})
        self.assertTrue(recs[0]["payload"]["reason"].startswith("refused (staged rows unreadable, no fallback)"))
        self.assertNotIn(os.path.abspath(self.traffic), outer.paths)

    def test_kh4_learner_uid_refuses_devset1_only(self):
        orig = A.os.getuid
        A.os.getuid = lambda: A.STRUCTURE_REFUSED_UID
        try:
            ad = A.ProtocolAdapter.__new__(A.ProtocolAdapter)
            with self.assertRaises(ValueError) as e:
                A.ProtocolAdapter.__init__(ad, self.d, os.path.join(self.d, "w"), [self.traffic], infer_structure=True)
            self.assertIn("learner uid", str(e.exception))
            try:   # staged passes the uid check (anything it raises later is not the uid refusal)
                A.ProtocolAdapter.__init__(ad, self.d, os.path.join(self.d, "w2"), [self.traffic], infer_structure=True,
                                           structure_source="staged")
            except ValueError as e2:
                self.assertNotIn("learner uid", str(e2))
        finally:
            A.os.getuid = orig

    def test_cli_refusals_come_before_any_repository_work(self):
        def run(*extra):
            t = tempfile.mkdtemp()
            r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "run", "dev_run.py"), "--work", os.path.join(t, "w"),
                                "--traffic", os.devnull, "--holdout", os.devnull, "--cand-cap", "1", "--repo", t] + list(extra),
                               capture_output=True, text=True, timeout=120)
            return r.returncode, (r.stdout + r.stderr).strip().splitlines()[-1]
        rc, last = run("--structure-source", "staged")
        self.assertTrue(rc and "needs --infer-structure" in last, last)
        rc, last = run("--infer-structure", "--gate", "isolated", "--synth", "auto", "--dev-projection", "engine")
        self.assertTrue(rc and "needs --structure-source staged" in last, last)


if __name__ == "__main__":
    unittest.main()
