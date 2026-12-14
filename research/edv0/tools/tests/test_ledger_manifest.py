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


if __name__ == "__main__":
    unittest.main()
