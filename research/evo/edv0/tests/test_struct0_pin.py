"""FREEZE-ALLOW-1 (red-team RT-2 P2(d)): struct0's freeze-time traffic pin. Made-up protocols only (no real traffic)."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from structure import struct0 as S   # noqa: E402
from adapter.protocol import adapter as A   # noqa: E402


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


class TrafficPin(unittest.TestCase):
    def setUp(self):
        S._PIN.clear()
        self.tdir = tempfile.mkdtemp()
        self.rows = S.synthetic_rows()
        self.f_dev = os.path.join(self.tdir, "f_dev.jsonl")
        with open(self.f_dev, "w") as f:
            for r in self.rows:
                f.write(json.dumps(r) + "\n")
        self.f_sha = sha(self.f_dev)

    def tearDown(self):
        S._PIN.clear()
        S._TEST_ALLOW.clear()
        shutil.rmtree(self.tdir)

    def refused(self, fn, *a):
        with self.assertRaises(S.Refused):
            fn(*a)

    def test_pinned_file_reads_and_gives_the_unpinned_structure(self):
        S._TEST_ALLOW.add(self.f_dev)
        free = S.structure(S.load_rows(self.f_dev), "PA")
        S._TEST_ALLOW.clear()
        S.pin_traffic(self.f_dev, self.f_sha)
        self.assertEqual(S.pinned_traffic(), {"path": os.path.realpath(self.f_dev), "sha256": self.f_sha})
        self.assertEqual(json.dumps(S.structure(S.load_rows(self.f_dev), "PA"), sort_keys=True), json.dumps(free, sort_keys=True))

    def test_second_path_refused(self):
        other = os.path.join(self.tdir, "copy_of_f.jsonl")
        shutil.copy(self.f_dev, other)              # same bytes, other path: still refused
        S._TEST_ALLOW.add(other)                     # the test allowlist is not consulted once pinned
        S.pin_traffic(self.f_dev, self.f_sha)
        self.refused(S.load_rows, other)
        self.refused(S.allowed_traffic, S.ALLOWED_TRAFFIC[0])   # dev set 1 (path check only, nothing read)

    def test_sha_mismatch_refused_and_no_rows_returned(self):
        S.pin_traffic(self.f_dev, self.f_sha)
        with open(self.f_dev, "a") as f:             # the file changes after the freeze
            f.write(json.dumps(S._row(9999, "PA", b"\xab\xcd\x01\x00\x05")) + "\n")
        self.refused(S.load_rows, self.f_dev)
        S._PIN.clear()
        S.pin_traffic(self.f_dev, "0" * 64)          # or the freeze record names another sha
        self.refused(S.load_rows, self.f_dev)

    def test_pin_cannot_move(self):
        S.pin_traffic(self.f_dev, self.f_sha)
        S.pin_traffic(self.f_dev, self.f_sha)        # same values: no-op
        other = os.path.join(self.tdir, "g_dev.jsonl")
        shutil.copy(self.f_dev, other)
        self.refused(S.pin_traffic, other, self.f_sha)
        self.refused(S.pin_traffic, self.f_dev, "1" * 64)
        self.assertEqual(S.pinned_traffic()["path"], os.path.realpath(self.f_dev))

    def test_bad_pins_refused(self):
        """The pinned file must not sit under any path refuse_path names (holdout, sealed, custody): such a pin is refused."""
        for rel in ("traffic_holdout.jsonl", "task_source_sealed_7c3e/f.jsonl", "custody/f.jsonl", "keyholder/f.jsonl"):
            p = os.path.join(self.tdir, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            shutil.copy(self.f_dev, p)
            self.refused(S.pin_traffic, p, sha(p))
        self.refused(S.pin_traffic, self.f_dev, self.f_sha.upper())     # not lower-case hex
        self.refused(S.pin_traffic, self.f_dev, self.f_sha[:16])
        self.assertIsNone(S.pinned_traffic())

    def test_symlink_swap_after_pin_does_not_repoint(self):
        """The pin holds the realpath taken at pin time: re-pointing a symlink later reaches neither the old nor a new file."""
        link = os.path.join(self.tdir, "f_link.jsonl")
        os.symlink(self.f_dev, link)
        S.pin_traffic(link, self.f_sha)
        self.assertEqual(S.pinned_traffic()["path"], os.path.realpath(self.f_dev))
        other = os.path.join(self.tdir, "other.jsonl")
        shutil.copy(self.f_dev, other)
        os.remove(link)
        os.symlink(other, link)
        self.refused(S.load_rows, link)
        self.assertEqual(len(S.load_rows(self.f_dev)), len(self.rows))

    def test_adapter_carrier(self):
        """The adapter option pins struct0 and records the pin in run_meta; structure_knowledge then reads the pinned file only."""
        ad = A.ProtocolAdapter.__new__(A.ProtocolAdapter)
        ad.infer_structure = False
        with self.assertRaises(ValueError):
            ad.pin_structure_traffic({"path": self.f_dev, "sha256": self.f_sha})
        ad.infer_structure = True
        with self.assertRaises(ValueError):
            ad.pin_structure_traffic({"path": self.f_dev})
        self.assertIsNone(S.pinned_traffic())
        ad.pin_structure_traffic({"path": self.f_dev, "sha256": self.f_sha})
        self.assertEqual(ad.structure_traffic_pin, {"path": os.path.realpath(self.f_dev), "sha256": self.f_sha})
        targets = os.path.join(self.tdir, "burned.json")
        with open(targets, "w") as f:
            json.dump(["PA"], f)
        saved = (S.BURNED_TARGETS_SHA256, os.environ.get("EVO_BURNED_TARGETS"))
        S.BURNED_TARGETS_SHA256, os.environ["EVO_BURNED_TARGETS"] = sha(targets), targets
        try:
            ad.m1_arm, ad.structure_transforms, ad.structure_log, ad.knowledge_hashes = "R-label", False, {}, {}
            ad.evidence = lambda gap: {"family_hint": "PA"}
            recs = ad.structure_knowledge({"gap_id": "g1"})
            self.assertEqual(ad.structure_log["g1"]["status"], "ok")
            self.assertTrue(recs and recs[0]["kind"] == "structure")
            with open(self.f_dev, "a") as f:          # F's file changes after the freeze: the step abstains, reads nothing
                f.write("\n")
            r = ad.structure_knowledge({"gap_id": "g2"})
            self.assertEqual(r[0]["kind"], "structure_abstain")
            self.assertIn("pinned sha256", r[0]["payload"]["reason"])
        finally:
            S.BURNED_TARGETS_SHA256 = saved[0]
            if saved[1] is None:
                os.environ.pop("EVO_BURNED_TARGETS", None)
            else:
                os.environ["EVO_BURNED_TARGETS"] = saved[1]

    def test_unpinned_behaviour_unchanged(self):
        self.refused(S.load_rows, self.f_dev)                           # not on the dev set 1 allowlist
        S._TEST_ALLOW.add(self.f_dev)
        self.assertEqual(len(S.load_rows(self.f_dev)), len(self.rows))

    def test_cli_pin_and_manifest(self):
        targets = os.path.join(self.tdir, "burned.json")
        with open(targets, "w") as f:
            json.dump(["PA"], f)
        out = os.path.join(self.tdir, "pa.json")
        base = [sys.executable, "-B", os.path.join(os.path.dirname(HERE), "structure", "struct0.py"), "--traffic", self.f_dev,
                "--targets", targets, "--targets-sha", sha(targets), "--target", "PA", "--no-cv", "--out", out]
        r = subprocess.run(base + ["--pin-traffic", self.f_dev, "--pin-sha", self.f_sha], capture_output=True, text=True, check=False)
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(out + ".manifest.json") as f:
            m = json.load(f)
        self.assertEqual(m["pinned_traffic"], {"path": os.path.realpath(self.f_dev), "sha256": self.f_sha})
        other = os.path.join(self.tdir, "copy.jsonl")
        shutil.copy(self.f_dev, other)
        r = subprocess.run(base + ["--pin-traffic", other, "--pin-sha", self.f_sha], capture_output=True, text=True, check=False)
        self.assertEqual(r.returncode, 2)
        self.assertIn("not the pinned file", r.stderr)
        r = subprocess.run(base + ["--pin-traffic", self.f_dev, "--pin-sha", "a" * 64], capture_output=True, text=True, check=False)
        self.assertEqual(r.returncode, 2)
        self.assertIn("does not match the pinned sha256", r.stderr)
        r = subprocess.run(base + ["--pin-traffic", self.f_dev], capture_output=True, text=True, check=False)
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
