"""REHEARSAL-1 items 2 and 5: under --counted, SYSTEM's WORK/d0_check.json (dev_run --expect-d0-tree, --d0-strip-report) must
show the D0 the freeze record pins (d0_tree, d0_strip_report_sha256) and a counted-shaped strip report; fail closed."""
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import check_setup as C   # noqa: E402

SR_SHA = "5" * 64
STRIP = {"sha256": SR_SHA, "label_token_source": "supplied", "counted": True, "go_only": True, "repin_pack": True,
         "tokenized": True, "catalog_aligned": True, "residue_files": 0}


def d0_check(tree, **over):
    return dict({"d0_tree": tree, "expect_d0_tree": tree[:16], "equal": True, "strip_report": dict(STRIP)}, **over)


def write_d0(d, tree):
    """A passing SYSTEM d0_check.json for tree; returns (its path, the freeze-record keys that pin it)."""
    p = os.path.join(d, "d0_check.json")
    with open(p, "w") as f:
        json.dump(d0_check(tree), f)
    return p, {"d0_tree": tree, "d0_strip_report_sha256": SR_SHA}


class D0CheckErrors(unittest.TestCase):
    T = "d" * 64
    REC = {"d0_tree": "d" * 64, "d0_strip_report_sha256": SR_SHA}

    def rs(self, tree=None):
        return {"payload": {"stage": "run_start", "tree": tree or self.T}}

    def test_pinned_d0_passes(self):
        self.assertEqual(C.d0_check_errors(d0_check(self.T), self.rs(), self.REC), [])

    def test_fail_closed(self):
        self.assertIn("needs --system-d0-check", C.d0_check_errors(None, self.rs(), self.REC)[0])
        errs = C.d0_check_errors(d0_check(self.T), self.rs(), {"protocols_md_sha256": "x"})
        self.assertTrue(any("freeze record lacks d0_tree, d0_strip_report_sha256" in e for e in errs), errs)

    def test_each_mismatch_is_named(self):
        cases = ((d0_check(self.T, equal=None), self.rs(), self.REC, "not started with --expect-d0-tree"),
                 (d0_check(self.T), self.rs("e" * 64), self.REC, "not SYSTEM's run_start tree"),
                 (d0_check(self.T), self.rs(), dict(self.REC, d0_tree="e" * 64), "not the freeze record's d0_tree"),
                 (d0_check(self.T), self.rs(), dict(self.REC, d0_strip_report_sha256="6" * 64), "strip report sha"),
                 (d0_check(self.T, strip_report=dict(STRIP, label_token_source="set-id (dev only)")), self.rs(), self.REC,
                  "not counted-shaped"),
                 (d0_check(self.T, strip_report=dict(STRIP, residue_files=1)), self.rs(), self.REC, "not counted-shaped"),
                 (d0_check(self.T, strip_report=None), self.rs(), self.REC, "not counted-shaped"))
        for chk, rs, rec, msg in cases:
            errs = C.d0_check_errors(chk, rs, rec)
            self.assertTrue(any(msg in e for e in errs), (msg, errs))

    def test_main_refuses_counted_without_the_d0_check(self):
        d = tempfile.mkdtemp()
        try:
            pm = os.path.join(d, "P.md")
            open(pm, "wb").write(b"stripped\n")
            sha = C.file_sha256(pm)
            chk, keys = write_d0(d, self.T)
            rec = os.path.join(d, "freeze.json")
            json.dump(dict({"protocols_md_sha256": sha}, **keys), open(rec, "w"))
            kw = {"go_only": True, "local_go_test": "off", "protocols_md": pm}
            meta = {"go_only": True, "local_verify": "replay only (replay-pass, test pending; go test at the gate)",
                    "m1_vocabulary": "exact", "protocols_md_sha256": sha, "m1_arm": "R-label", "m2_max_candidates": 200}
            run = {"labels": "supplied", "cap": 40, "adapter_kwargs": kw, "adapter_meta": meta, "arm_localize": {"applied": True},
                   "gate_setting": {"d0_tree": self.T}, "expect_d0_tree": {"d0_tree": self.T, "equal": True}}
            p, rs = os.path.join(d, "r.json"), os.path.join(d, "rs.json")
            json.dump(run, open(p, "w"))
            json.dump({"payload": {"stage": "run_start", "tree": self.T, "adapter_meta": meta}}, open(rs, "w"))
            base = ["--counted", p, "--system-run-start", rs, "--protocols-sha256", sha, "--protocols-record", rec]
            self.assertEqual(C.main(base + ["--system-d0-check", chk]), 0)
            self.assertEqual(C.main(base), 1)
            json.dump(d0_check(self.T, strip_report=dict(STRIP, counted=False)), open(chk, "w"))
            self.assertEqual(C.main(base + ["--system-d0-check", chk]), 1)
        finally:
            shutil.rmtree(d)


if __name__ == "__main__":
    unittest.main()
