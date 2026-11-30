import os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import control as C, gen, xor_reader as X


class T(unittest.TestCase):
    def test_control_detected_main_not(self):
        main = C.main_read("t-main", n=60)
        ctl = C.control_read("t-ctl", n=60, share=1.0)
        self.assertTrue(ctl["FAIL"])
        self.assertFalse(main["FAIL"])
        self.assertEqual(C.verdict(main, ctl), "PASS")
        self.assertEqual(C.verdict(main, main), "NOT TESTED (control not detected)")

    def test_pool_files_equal_in_memory(self):
        ts = gen.build("t-pipe", 5)
        out = tempfile.mkdtemp()
        gen.write_pool(ts, out)
        files = X.rows_from_pool(out)
        mem = {tuple(sorted(t["fields"])): [m.hex() for m, _, _ in t["parts"]["train"]] for t in ts}
        for hexes, true in files:
            self.assertEqual(mem[tuple(sorted(true))], hexes)
        self.assertFalse(os.path.exists(os.path.join(out, "pool", ts[0]["id"], "claims.json")))

    def test_default_tasks_unchanged_by_graded_param(self):
        a = gen.build("t-same", 3)
        b = gen.build("t-same", 3, agree_share=None)
        self.assertEqual([[m for m, _, _ in t["parts"]["train"]] for t in a], [[m for m, _, _ in t["parts"]["train"]] for t in b])

    def test_reasons_use_gate_credit(self):
        r = C.reasons("t-rs", n=10, share=1.0)
        self.assertTrue(all(0.0 <= x["credit"] <= 1.0 for x in r))


if __name__ == "__main__":
    unittest.main()
