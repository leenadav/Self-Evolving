"""ledger_index: citations, store status, add and verify on synthetic folders only."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ledger_index as L   # noqa: E402


def write(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(s)


class LedgerIndex(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.d = self.t.name
        self.store = os.path.join(self.d, "store")
        self.rec = os.path.join(self.d, "rec")
        self.led = os.path.join(self.d, "run.jsonl")
        write(self.led, '{"payload": {"stage": "run_start"}}\n')
        self.sha = L.sha256_file(self.led)

    def tearDown(self):
        self.t.cleanup()

    def test_self_test(self):
        L.self_test()

    def test_jsonl_and_nested_keys(self):
        write(os.path.join(self.rec, "RUNS.jsonl"), json.dumps({"a": [{"replay_ledger_sha256": self.sha}]}) + "\n" + json.dumps({"ledger_sha8": "0badc0de"}) + "\n")
        self.assertEqual(set(L.citations([self.rec])), {self.sha, "0badc0de"})

    def test_text_forms(self):
        write(os.path.join(self.rec, "R.md"), "Ledger sha c6b14a01, (ledger 1493a90d); ledger_sha256=%s\nhead 81e043b8 tree fd835a82\n" % self.sha)
        self.assertEqual(set(L.citations([self.rec])), {"c6b14a01", "1493a90d", self.sha})

    def test_skips_void_holdout_and_hidden_names(self):
        write(os.path.join(self.rec, "void_dk5_run1", "x.json"), json.dumps({"ledger_sha256": "aa" * 32}))
        write(os.path.join(self.rec, "dk5_h.jsonl"), json.dumps({"ledger_sha256": "bb" * 32}) + "\n")
        write(os.path.join(self.rec, "traffic_holdout.jsonl"), json.dumps({"ledger_sha256": "cc" * 32}) + "\n")
        write(os.path.join(self.rec, "e2e1_hidden_q", "y.json"), json.dumps({"ledger_sha256": "dd" * 32}))
        self.assertEqual(L.citations([self.rec]), {})

    def test_status_and_counts(self):
        write(os.path.join(self.rec, "o.json"), json.dumps({"ledger_sha256": self.sha, "b": {"ledger_sha8": "12345678"}}))
        L.add(self.led, self.store, "dk3", "run 2", "a070d02c", expect=self.sha[:8])
        r = L.scan([self.rec], self.store)
        self.assertEqual(r["counts"], {"cited": 2, "present": 1, "missing": 1, "mismatched": 0, "label_only_entries": 0})
        row = [x for x in r["rows"] if x["status"] == "present"][0]
        self.assertEqual((row["set"], row["run_label"]), ("dk3", "run 2"))
        self.assertEqual(L.verify(self.store), {"entries": 1, "problems": []})

    def test_mismatch_when_file_changed(self):
        L.add(self.led, self.store, "dk3", "run 2", "h", expect=self.sha)
        with open(os.path.join(self.store, self.sha[:8], "run.jsonl"), "a") as f:
            f.write("{}\n")
        self.assertEqual(L.status(self.store, self.sha)[0], "sha-mismatch")
        self.assertEqual(L.verify(self.store)["problems"], ["hash differs for %s" % self.sha[:8]])

    def test_add_is_idempotent_and_refuses_other_content(self):
        self.assertEqual(L.add(self.led, self.store, "dk5", "r", "h", expect=self.sha), L.add(self.led, self.store, "dk5", "r", "h", expect=self.sha))
        with open(os.path.join(self.store, self.sha[:8], "run.jsonl"), "w") as f:
            f.write("other\n")
        with self.assertRaises(SystemExit):
            L.add(self.led, self.store, "dk5", "r", "h", expect=self.sha)

    def test_main_scan_prints_counts(self):
        import io
        import contextlib
        write(os.path.join(self.rec, "o.json"), json.dumps({"ledger_sha256": self.sha}))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            L.main(["scan", self.rec, "--store", self.store])
        self.assertIn("cited 1, present 0, missing 1, mismatched 0; label-only store entries 0", buf.getvalue())

    def test_unlisted_set_is_refused(self):
        for bad in ("e2e1", "hidden", "dk6", ""):
            with self.assertRaises(SystemExit):
                L.add(self.led, self.store, bad, "r", "h", expect=self.sha)
        self.assertFalse(os.path.exists(os.path.join(self.store, "INDEX.json")))
        with self.assertRaises(SystemExit):   # the CLI refuses it too
            L.main(["add", self.led, "--store", self.store, "--set", "e2e1", "--run-label", "r", "--head", "h", "--expect-sha", self.sha])

    def test_exactly_one_provenance(self):
        with self.assertRaises(SystemExit):
            L.add(self.led, self.store, "dk2", "r", "h")
        with self.assertRaises(SystemExit):
            L.add(self.led, self.store, "dk2", "r", "h", expect=self.sha, cited_by_label=True)

    def test_label_entry_never_present_for_other_citation(self):
        write(os.path.join(self.rec, "o.json"), json.dumps({"ledger_sha256": "ab" * 32}))
        s = L.add(self.led, self.store, "dk2", "harness run 1", "a9109345", cited_by_label=True)
        e = L.load_index(self.store)["entries"][s]
        self.assertEqual((e["cited_by"], e["note"]), ("label", L.LABEL_NOTE))
        r = L.scan([self.rec], self.store)
        self.assertEqual((r["counts"]["present"], r["counts"]["missing"], r["counts"]["label_only_entries"]), (0, 1, 1))

    def test_wrapper_kind_and_grown(self):
        old = "1493a90d"
        write(os.path.join(self.rec, "R.md"), "Ledger: wrapper (file sha %s)\nledger %s\n" % (old, old))
        with self.assertRaises(SystemExit):   # grown is for wrappers only
            L.add(self.led, self.store, "dk5", "arms", "h", kind="run", grown_from=old)
        s = L.add(self.led, self.store, "dk5", "arms", "h", kind="wrapper", grown_from=old)
        self.assertTrue(os.path.exists(os.path.join(self.store, s[:8], "ledger.jsonl")))
        self.assertFalse(os.path.exists(os.path.join(self.store, old)))   # never stored under the old sha
        st = L.status(self.store, old)
        self.assertEqual((st[0], st[2]), ("sha-mismatch", "grown"))
        self.assertEqual(L.scan([self.rec], self.store)["counts"]["mismatched"], 1)
        self.assertEqual(L.verify(self.store)["problems"], [])
        with self.assertRaises(SystemExit):   # one entry, one kind
            L.add(self.led, self.store, "dk5", "arms", "h", kind="run", expect=self.sha)


    def test_manifest_lists_present_cited_ledgers_only(self):
        write(os.path.join(self.rec, "o.json"), json.dumps({"ledger_sha256": self.sha}))
        with self.assertRaises(SystemExit):   # a cited ledger missing from the store blocks the manifest
            L.manifest([self.rec], self.store)
        L.add(self.led, self.store, "dk3", "a label naming /some/path", "h", expect=self.sha)
        m = L.manifest([self.rec], self.store)
        self.assertEqual(m["entries"], [{"sha256": self.sha, "bytes": os.path.getsize(self.led), "label": "dk3:run:" + self.sha[:8]}])


if __name__ == "__main__":
    unittest.main()
