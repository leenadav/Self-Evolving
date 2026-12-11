"""PDM (research/evo/edv0/study/probe_directed.py): planted-source and planted-probe tests, no Go build."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "study"))
import probe_directed as PD   # noqa: E402
from adapter.protocol import frames as FR   # noqa: E402

SRC = """func f(data []byte) error {
	if len(data) < 37 {
		return parsing.Malformed("a")
	}
	if len(data) > 0x40 || len(data[4:]) <= 12 {
		return parsing.Malformed("b")
	}
	if len(data) < 37 {
		return parsing.Malformed("dup")
	}
	x := len(items) == 0
	return nil
}
"""


class CutTo(unittest.TestCase):
    def test_values_k_minus_1_k_plus_1_sorted_dedup(self):
        v = PD.cut_to_values(SRC)
        self.assertEqual(v, sorted(set(v)))
        self.assertEqual(v, [0, 1, 11, 12, 13, 36, 37, 38, 63, 64, 65])   # 37 twice deduplicated, 0x40 = 64, 0 gives -1 dropped

    def test_cap_12(self):
        src = "\n".join("if len(d) < %d {" % (10 * i) for i in range(1, 9))
        v = PD.cut_to_values(src)
        self.assertEqual(len(v), PD.MAX_CUT)
        self.assertEqual(v, sorted(v))

    def test_no_len_term_no_values(self):
        self.assertEqual(PD.cut_to_values("if n > 64 {\n x := 3\n"), [])

    def test_cut_payload(self):
        self.assertEqual(PD.cut_payload(b"abcdef", 3), b"abc")
        self.assertEqual(PD.cut_payload(b"ab", 4), b"ab\x00\x00")
        self.assertEqual(PD.cut_payload(b"ab", 0), b"")


class Selection(unittest.TestCase):
    def test_depth_counts_distinct_function_probes(self):
        e = "EVOPROBEa_1_0 5\nEVOPROBEa_1_0 6\nEVOPROBEb_2_0 7\nEVOPROBEz_9_0 1\n"
        self.assertEqual(PD.depth_of(e, ["a_1_0", "b_2_0", "c_3_0"]), 2)

    def test_best_8_by_depth_then_id(self):
        scored = [("m%02d" % i, i % 3) for i in range(20)]
        best = PD.select_best(scored)
        self.assertEqual(len(best), 8)
        self.assertEqual([d for i, d in sorted(scored, key=lambda x: (-x[1], x[0]))[:8]], [2] * 6 + [1] * 2)
        self.assertEqual(best, sorted(best, key=lambda i: (-dict(scored)[i], i)))


def seeds():
    return [("s1", FR.encode("tcp", [("C", b"\x00\x00\x00\x08abcdefgh")])), ("s2", FR.encode("tcp", [("C", b"\x00\x00\x00\x08ABCDEFGH")]))]


def planted_replay(items):
    """A guard line prints only for a payload of 5 bytes or fewer; depth 1 for a payload under 12 bytes."""
    out = {}
    for i, b in items:
        parsed = PD.FA._first_c(b)
        n = len(parsed[2][parsed[3]][1]) if parsed else 99
        e = ""
        if n < 12:
            e += "EVOPROBEfn_1_0 %d\n" % n
        if n <= 5:
            e += "EVOPROBEgd_2_0 %d\n" % n
        out[i] = e
    return out


class Search(unittest.TestCase):
    def run_arm(self, arm):
        return PD.search(arm, seeds(), planted_replay, ["fn_1_0", "gd_2_0"], ["gd_2_0"], [3, 4, 5])

    def test_control_is_one_round_of_the_grammar(self):
        r = self.run_arm("CONTROL")
        self.assertEqual(len(r["rounds"]), 1)
        self.assertEqual(r["reach"]["gd_2_0"], 0, "the grammar alone never makes a payload of 5 bytes or fewer here")

    def test_full_reaches_with_cut_to_and_is_deterministic(self):
        a, b = self.run_arm("PDM-FULL"), self.run_arm("PDM-FULL")
        self.assertGreater(a["reach"]["gd_2_0"], 0)
        self.assertEqual({k: v for k, v in a.items() if k != "_bytes"}, {k: v for k, v in b.items() if k != "_bytes"})
        self.assertEqual(a["_bytes"], b["_bytes"])

    def test_depth_arm_runs_three_rounds_within_caps(self):
        r = self.run_arm("PDM-DEPTH")
        self.assertLessEqual(len(r["rounds"]), PD.ROUNDS)
        self.assertTrue(all(x["mutants"] <= PD.PER_ROUND for x in r["rounds"]))
        self.assertLessEqual(r["replays"], PD.PER_FUNCTION)

    def test_function_cap(self):
        saved = PD.PER_FUNCTION
        PD.PER_FUNCTION = 10
        try:
            self.assertLessEqual(self.run_arm("PDM-FULL")["replays"], 10)
        finally:
            PD.PER_FUNCTION = saved


class OptIn(unittest.TestCase):
    def test_nothing_imports_the_study(self):
        root = os.path.dirname(HERE)
        for d in ("run", "adapter", "core"):
            for dp, _, fs in os.walk(os.path.join(root, d)):
                for f in fs:
                    if f.endswith(".py"):
                        with open(os.path.join(dp, f)) as fh:
                            self.assertNotIn("probe_directed", fh.read(), os.path.join(dp, f))


if __name__ == "__main__":
    unittest.main()
