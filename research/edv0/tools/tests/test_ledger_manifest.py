"""LEDGER-2: the committed manifest covers every ledger research/edv0/triage_records cites (and the check itself)."""
import io
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import check_ledger_manifest as C   # noqa: E402


class LedgerManifest(unittest.TestCase):
    def test_self_test(self):
        C.self_test()

    def test_every_cited_ledger_is_in_the_manifest(self):
        missing, unused = C.check()
        buf = io.StringIO()
        C.report(missing, unused, buf)
        self.assertEqual(missing, [], buf.getvalue())
        for lab in unused:   # warn only
            sys.stderr.write("warn: manifest entry %s is cited nowhere\n" % lab)

    def test_manifest_holds_hashes_sizes_labels_only(self):
        import json
        with open(C.MANIFEST) as f:
            man = json.load(f)
        for e in man["entries"]:
            self.assertEqual(set(e), {"sha256", "bytes", "label"})
            self.assertEqual(len(e["sha256"]), 64)
            self.assertNotIn("/", e["label"])


    def test_content_mode_against_store_when_present(self):
        store = os.environ.get("LEDGER_STORE", "/mnt/project-files/edv0/ledger_store")
        buf = io.StringIO()
        if not os.path.isdir(store):   # CI: no store; citation mode only, said explicitly
            C.report([], [], buf)
            self.assertIn("content not verified", buf.getvalue())
            return
        bad = C.check_content(store)
        self.assertEqual(bad, [], bad)

    def test_tampered_store_file_fails(self):
        import hashlib
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            data = b"ledger line\n"
            sh = hashlib.sha256(data).hexdigest()
            os.makedirs(os.path.join(t, sh[:8]))
            with open(os.path.join(t, sh[:8], "ledger.jsonl"), "wb") as f:
                f.write(b"ledger line!\n")
            man = os.path.join(t, "m.json")
            with open(man, "w") as f:
                json.dump({"entries": [{"sha256": sh, "bytes": len(data), "label": "dk5:wrapper:x"}]}, f)
            self.assertEqual(C.check_content(t, man), [("dk5:wrapper:x", "sha256 differs")])
            with open(os.path.join(t, sh[:8], "ledger.jsonl"), "wb") as f:
                f.write(data)
            self.assertEqual(C.check_content(t, man), [])


if __name__ == "__main__":
    unittest.main()
