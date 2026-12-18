"""v8 R5 (CF 14 Dec 21:28Z): under --counted the supplied PROTOCOLS.md sha is a ledgered input, fail closed; and CF R1:
SYSTEM's dev-only VS-1 options (gap_kind, candidate_hook, learner_strip) are refused in a counted run."""
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import check_setup as C   # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.pm = os.path.join(self.d, "PROTOCOLS_stripped.md")
        with open(self.pm, "wb") as f:
            f.write(b"stripped protocols file\n")
        self.sha = C.file_sha256(self.pm)
        self.rec = self.record(self.sha)

    def tearDown(self):
        shutil.rmtree(self.d)

    def record(self, sha, name="freeze.json"):
        p = os.path.join(self.d, name)
        with open(p, "w") as f:
            json.dump({"protocols_md_sha256": sha} if sha is not None else {"other": 1}, f)
        return p

    def run_(self, sha=None, path=None):
        return {"adapter_kwargs": {"protocols_md": path or self.pm},
                "adapter_meta": {"protocols_md_sha256": sha or self.sha}}

    def rs(self, sha=None, **extra):
        p = {"stage": "run_start", "adapter_meta": {"protocols_md_sha256": sha or self.sha}}
        p.update(extra)
        return {"payload": p}


class ProtocolsSha(Base):
    def test_all_equal_passes_and_prints_the_record_sha(self):
        errs, info = C.protocols_errors([("a", self.run_())], self.rs(), self.sha, self.rec)
        self.assertEqual(errs, [])
        self.assertIn(C.file_sha256(self.rec), info[0])

    def test_missing_option_is_refused_by_name(self):
        errs, _ = C.protocols_errors([("a", self.run_())], self.rs(), None, self.rec)
        self.assertTrue(any("--protocols-sha256" in e for e in errs), errs)
        errs, _ = C.protocols_errors([("a", self.run_())], self.rs(), self.sha, None)
        self.assertTrue(any("--protocols-record" in e for e in errs), errs)

    def test_not_a_sha_is_refused(self):
        errs, _ = C.protocols_errors([], None, "cf28", self.rec)
        self.assertTrue(any("not a lower-case sha256" in e for e in errs), errs)

    def test_declared_differs_from_record(self):
        errs, _ = C.protocols_errors([("a", self.run_())], self.rs(), self.sha, self.record("1" * 64, "r2.json"))
        self.assertTrue(any("differs from the record" in e for e in errs), errs)

    def test_record_without_the_key_or_unreadable(self):
        errs, _ = C.protocols_errors([], None, self.sha, self.record(None, "r3.json"))
        self.assertTrue(any("has no protocols_md_sha256" in e for e in errs), errs)
        errs, _ = C.protocols_errors([], None, self.sha, os.path.join(self.d, "missing.json"))
        self.assertTrue(any("unreadable" in e for e in errs), errs)

    def test_file_bytes_differ_from_declared(self):
        other = os.path.join(self.d, "other.md")
        with open(other, "wb") as f:
            f.write(b"not the stripped file\n")
        errs, _ = C.protocols_errors([("a", self.run_(path=other))], self.rs(), self.sha, self.rec)
        self.assertTrue(any("hashes to" in e for e in errs), errs)

    def test_unreadable_file_is_refused_not_skipped(self):
        errs, _ = C.protocols_errors([("a", self.run_(path=os.path.join(self.d, "gone.md")))], self.rs(), self.sha, self.rec)
        self.assertTrue(any("unreadable" in e for e in errs), errs)

    def test_dev_default_sha_is_refused_in_a_counted_run(self):
        rec = self.record(C.PROTOCOLS_SHA256, "dev.json")
        errs, _ = C.protocols_errors([], None, C.PROTOCOLS_SHA256, rec)
        self.assertTrue(any("dev pack" in e for e in errs), errs)

    def test_system_run_start_sha_differs_from_declared(self):
        errs, _ = C.protocols_errors([("a", self.run_())], self.rs(sha="2" * 64), self.sha, self.rec)
        self.assertTrue(any(e.startswith("SYSTEM run_start adapter_meta.protocols_md_sha256") for e in errs), errs)
        errs = C.system_run_start_errors([("a", self.run_())], self.rs(sha="2" * 64), counted=True)   # check (d) too
        self.assertTrue(any(e.startswith("adapter_meta.protocols_md_sha256") for e in errs), errs)

    def test_run_meta_sha_differs_from_declared(self):
        errs = C.counted_errors("a", self.run_(sha="3" * 64), self.sha)
        self.assertTrue(any("protocols_md_sha256" in e for e in errs), errs)


class DevOnlyRefused(Base):
    def test_each_vs1_option_in_run_start_is_refused(self):
        self.assertEqual(C.dev_only_errors([("a", self.run_())], self.rs()), [])
        for k, v in (("gap_kind", "whole_family"), ("candidate_hook", [{"source": "s", "diff_sha256": "x"}]),
                     ("learner_strip", {"changed": 3})):
            errs = C.dev_only_errors([("a", self.run_())], self.rs(**{k: v}))
            self.assertEqual(len(errs), 1, errs)
            self.assertIn(k, errs[0])

    def test_vs1_option_in_an_arm_run_is_refused(self):
        errs = C.dev_only_errors([("a", dict(self.run_(), gap_kind="whole_family"))], self.rs())
        self.assertTrue(errs and "a: records gap_kind" in errs[0], errs)

    def test_main_refuses_counted_run_start_with_a_dev_only_option(self):
        t = "d" * 64
        kw = {"go_only": True, "local_go_test": "off", "protocols_md": self.pm}
        meta = {"go_only": True, "local_verify": "replay only (replay-pass, test pending; go test at the gate)",
                "m1_vocabulary": "exact", "protocols_md_sha256": self.sha, "m1_arm": "R-label", "m2_max_candidates": 200}
        run = {"labels": "supplied", "cap": 40, "adapter_kwargs": kw, "adapter_meta": meta, "arm_localize": {"applied": True},
               "gate_setting": {"d0_tree": t}, "expect_d0_tree": {"d0_tree": t, "equal": True}}
        p, rs = os.path.join(self.d, "r.json"), os.path.join(self.d, "rs.json")
        json.dump(run, open(p, "w"))
        import test_counted_d0_check as D0
        chk, d0keys = D0.write_d0(self.d, t)        # REHEARSAL-1: SYSTEM's d0_check.json and the record's D0 pins
        with open(self.rec, "w") as f:
            json.dump(dict({"protocols_md_sha256": self.sha}, **d0keys), f)
        argv = ["--counted", p, "--system-run-start", rs, "--protocols-sha256", self.sha, "--protocols-record", self.rec,
                "--system-d0-check", chk]
        json.dump({"payload": {"stage": "run_start", "tree": t, "adapter_meta": meta}}, open(rs, "w"))
        self.assertEqual(C.main(argv), 0)
        for k in C.DEV_ONLY_RUN_START_KEYS:
            json.dump({"payload": {"stage": "run_start", "tree": t, "adapter_meta": meta, k: "x"}}, open(rs, "w"))
            self.assertEqual(C.main(argv), 1, k)


if __name__ == "__main__":
    unittest.main()
