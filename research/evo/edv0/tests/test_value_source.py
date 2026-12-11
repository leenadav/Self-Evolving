"""Value-source meter (study/value_source.py): planted-library tests, no Go build."""
import collections
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "study"))
import value_source as VS   # noqa: E402
from run import threshold as TS   # noqa: E402

SRC = """func f(data []byte) error {
	if len(data) < 37 || data[2] == 0x10 {
		return parsing.Malformed("a")
	}
	return nil
}
"""
PATH = "go/x.go"
LINES = SRC.split("\n")
# library: 20 decimal tokens 1..20 with descending frequency (1 most frequent), plus hex tokens
LIB = collections.Counter({str(i): 100 - i for i in range(1, 21)})
LIB.update({"0x10": 50, "0x20": 49})


def guards():
    return TS.guards(PATH, LINES, [2])


class T(unittest.TestCase):
    def test_guards_found(self):
        self.assertEqual(len(guards()), 2)

    def test_emit_capped_and_partition(self):
        g = guards()[0]   # len(data) < 37, decimal literal
        row = VS.meter_literal(PATH, LINES, g, LIB, [37, 3, 12, 99, 38, 36, 3])
        self.assertEqual(row["lib_emit"], 8)
        self.assertEqual(row["lib_compat"], 21)   # 1..20 plus 0x20 = 32 (0x10 repeats 16)
        self.assertEqual(row["obs"], 6)
        self.assertEqual(row["obs_current"], 1)
        # 3 emitted (rank 3 <= 8); 12 in library beyond the cap; 99, 38, 36 in neither (38 and 36 at distance 1)
        self.assertEqual((row["a"], row["b"], row["c"], row["c1"]), (1, 1, 3, 2))
        self.assertTrue(all(row["checks"].values()))

    def test_second_literal_is_its_own(self):
        g = guards()[1]   # data[2] == 0x10; hex compat tokens are the decimal-leading ones too (digit-leading)
        row = VS.meter_literal(PATH, LINES, g, LIB, [0x10, 5])
        self.assertEqual(row["obs_current"], 1)
        self.assertEqual(row["lib_emit"], 8)
        self.assertTrue(all(row["checks"].values()))

    def test_no_obs(self):
        g = guards()[0]
        row = VS.meter_literal(PATH, LINES, g, LIB, [])
        self.assertEqual((row["obs"], row["a"], row["b"], row["c"]), (0, 0, 0, 0))

    def test_literal_span_inside_term(self):
        code = LINES[1].split("//", 1)[0]
        s = VS.term_span(code, "data[2] == 0x10")
        self.assertEqual(code[s[0]:s[1]], "0x10")


if __name__ == "__main__":
    unittest.main()
