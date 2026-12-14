"""FREEZE-RECORD and DETERMINISM-PAIR (record-only freeze tools): their self-tests, and the flag parser on this checkout's dev_run."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import determinism_pair as D   # noqa: E402
import freeze_record as F   # noqa: E402


class FreezeTools(unittest.TestCase):
    def test_self_tests(self):
        F.self_test()
        D.self_test()

    def test_dev_run_flags_parse(self):
        with open(os.path.join(F.REPO, F.DEV_RUN)) as f:
            flags = F.parse_flags(f.read())
        for req in ("--work", "--traffic", "--holdout", "--cand-cap"):
            self.assertTrue(flags[req]["required"], req)
        self.assertEqual(flags["--gate"]["default"], "stub")
        self.assertFalse(flags["--gate"]["opt_in"])


if __name__ == "__main__":
    unittest.main()
