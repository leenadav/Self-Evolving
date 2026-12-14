"""COUNTED-READINESS: report-only table of committed counted-use records per widening rule."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import counted_readiness as C   # noqa: E402


class CountedReadiness(unittest.TestCase):
    def test_self_test(self):
        C.self_test()

    def test_rules_match_the_loop_code(self):
        sys.path.insert(0, os.path.join(C.REPO, "research", "evo", "edv0", "run"))
        import localize   # noqa: E402
        self.assertEqual(tuple(localize.WIDEN_RULES), C.RULES)

    def test_repo_table_has_only_found_or_missing(self):
        res = C.readiness()
        self.assertEqual(set(res), set(C.RULES))
        for row in res.values():
            self.assertEqual(set(row), {p for p, _ in C.PRECONDITIONS})
            for cell in row.values():
                self.assertIn(cell[0], ("FOUND", "MISSING"))
        text = C.table(res)
        self.assertNotIn("ready |", text)
        self.assertIn("not a verified record", text)


if __name__ == "__main__":
    unittest.main()
