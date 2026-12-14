"""RECORDS-SUMS / RECORDS-INDEX: triage_records SHA256SUMS match, and README rows and the tree agree."""
import io
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import check_records_sums as C   # noqa: E402


class RecordsSums(unittest.TestCase):
    def test_self_test(self):
        C.self_test()

    def test_committed_records_match_their_sums(self):
        res = C.check()
        self.assertTrue(res, "no SHA256SUMS found under %s" % C.RECORDS)
        buf = io.StringIO()
        self.assertEqual(C.report(res, buf), 0, buf.getvalue())

    def test_tampered_copy_fails(self):
        src = C.sums_dirs(C.RECORDS)[0]
        tmp = tempfile.mkdtemp()
        try:
            dst = os.path.join(tmp, "copy")
            shutil.copytree(src, dst)
            listed, _ = C.parse_sums(os.path.join(dst, C.SUMS))
            victim = sorted(listed)[0]
            with open(os.path.join(dst, victim), "ab") as f:
                f.write(b"x")
            got = {r: p for r, _, p in C.check(tmp)}
            self.assertIn((victim, "sha256 differs"), got["copy"])
            self.assertEqual(C.report(C.check(tmp), io.StringIO()), 1)
        finally:
            shutil.rmtree(tmp)

    def test_readme_rows_and_tree_agree(self):
        self.assertGreater(len(C.parse_readme(os.path.join(C.RECORDS, C.README))), 0)
        problems = C.check_index()
        buf = io.StringIO()
        self.assertEqual(C.report_index(problems, buf), 0, buf.getvalue())
        self.assertIn("result labels not checked", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
