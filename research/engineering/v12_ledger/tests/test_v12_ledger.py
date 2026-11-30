import json, os, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import v12_ledger as L

G = "genesis-test"


class Chain(unittest.TestCase):
    def test_append_and_verify(self):
        p = os.path.join(tempfile.mkdtemp(), "l.jsonl")
        L.append(p, G, "start", 1, "a")
        L.append(p, G, "end", 1, "b", report_sha256="ab")
        self.assertEqual(L.verify(p, G)[0], 2)

    def test_edit_delete_and_reorder_break_the_chain(self):
        p = os.path.join(tempfile.mkdtemp(), "l.jsonl")
        for i in range(3):
            L.append(p, G, "e", i, "n")
        rows = open(p).read().splitlines()
        for bad in ([rows[0].replace('"n"', '"x"')] + rows[1:], rows[1:], [rows[1], rows[0], rows[2]]):
            open(p, "w").write("\n".join(bad) + "\n")
            with self.assertRaises(AssertionError):
                L.verify(p, G)


if __name__ == "__main__":
    unittest.main()
