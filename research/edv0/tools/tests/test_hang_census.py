"""hang_census: synthetic fixtures only (fake Go dumps per class, a synthetic Go file for the L1-L3 columns, first-match order)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import hang_census as H   # noqa: E402

EDIT = "protocols/framed/x.go"


def dump(*gs):
    """gs: (state, [(path, line)]) -> Go traceback text."""
    out = []
    for k, (state, frames) in enumerate(gs, 1):
        out.append("goroutine %d [%s]:" % (k, state))
        for p, n in frames:
            out.append("pkg.fn(...)")
            out.append("\t%s:%d +0x2a" % (p, n))
        out.append("")
    return H.parse_dump("\n".join(out), EDIT, 100, 140)


DET_EDIT = ("/w/go/internal/protocols/framed/x.go", 120)
DET_OTHER = ("/w/go/internal/engine/dispatch.go", 50)
RUNTIME = ("/usr/local/go/src/runtime/proc.go", 300)
JSON = ("/usr/local/go/src/encoding/json/decode.go", 200)
CMD = ("/w/go/cmd/detector/replay.go", 40)


class ParseDump(unittest.TestCase):
    def test_states_and_flags(self):
        g = dump(("running", [DET_EDIT, CMD]), ("chan receive", [RUNTIME]), ("IO wait, 2 minutes", [DET_OTHER]))
        self.assertEqual([x["state"] for x in g], ["running", "chan receive", "IO wait"])
        self.assertEqual([x["in_edited"] for x in g], [True, False, False])
        self.assertEqual([x["in_detector"] for x in g], [True, False, True])

    def test_edited_range_is_respected(self):
        g = H.parse_dump("goroutine 1 [running]:\nf()\n\t/w/go/internal/protocols/framed/x.go:99 +0x1\n", EDIT, 100, 140)
        self.assertFalse(g[0]["in_edited"])
        self.assertTrue(g[0]["in_detector"])

    def test_harness_and_json_are_not_detector(self):
        g = dump(("running", [JSON, CMD, ("/w/go/internal/ojson/ojson.go", 9)]))
        self.assertFalse(g[0]["in_detector"])

    def test_trimpath_frames(self):
        # the adapter builds with -trimpath: frames are module paths and stdlib frames have no /src/
        t = ("goroutine 1 [running]:\nf()\n\tgithub.com/o/protocol-detector/go/internal/protocols/framed/x.go:120 +0x1\n"
             "\tgithub.com/o/protocol-detector/go/internal/replay/replay.go:80 +0x1\n\truntime/proc.go:283 +0x1\n"
             "goroutine 2 [chan receive]:\ng()\n\truntime/chan.go:10 +0x1\n\tgithub.com/o/protocol-detector/go/cmd/protodetect/main.go:5 +0x1\n")
        g = H.parse_dump(t, EDIT, 100, 140)
        self.assertEqual([(x["in_edited"], x["in_detector"]) for x in g], [(True, True), (False, False)])

    def test_newer_header_and_frame_suffixes(self):
        # the format the pinned Go prints on SIGQUIT: gp/m/mp in the header, fp/sp/pc after the frame offset
        t = ("SIGQUIT: quit\nPC=0x48fc41 m=0 sigcode=0\n\n"
             "goroutine 0 gp=0xf25c20 m=0 mp=0xf26e00 [idle]:\nruntime.futex(0x1)\n"
             "\truntime/sys_linux_amd64.s:575 +0x21 fp=0x7ffd sp=0x7ffd pc=0x48fc41\nruntime.mPark(...)\n\truntime/proc.go:1985\n\n"
             "goroutine 1 gp=0xc000002380 m=nil [running]:\np.f()\n"
             "\tgithub.com/o/protocol-detector/go/internal/protocols/framed/x.go:120 +0x45 fp=0xc0 sp=0xc0 pc=0x5\n")
        g = H.parse_dump(t, EDIT, 100, 140)
        self.assertEqual([(x["id"], x["state"]) for x in g], [(0, "idle"), (1, "running")])
        self.assertEqual(g[0]["frames"], [("runtime/proc.go", 1985)])   # the .s frame is not a .go file
        self.assertEqual((g[1]["in_edited"], g[1]["in_detector"]), (True, True))

    def test_suffix_match_needs_whole_path_tail(self):
        g = H.parse_dump("goroutine 1 [running]:\nf()\n\t/w/go/internal/protocols/framed/notx.go:120 +0x1\n", EDIT, 100, 140)
        self.assertFalse(g[0]["in_edited"])


class ClassifyInput(unittest.TestCase):
    def test_h4_build_failed(self):
        self.assertEqual(H.classify_input(False, False, 1.0, dump(("running", [DET_EDIT]))), "H4")

    def test_h4_no_detector_frame(self):
        self.assertEqual(H.classify_input(True, False, 1.0, dump(("running", [JSON, CMD]), ("sleep", [RUNTIME]))), "H4")

    def test_h1(self):
        self.assertEqual(H.classify_input(True, False, 0.97, dump(("running", [DET_EDIT, CMD]))), "H1")

    def test_h1_runnable_rev2(self):
        self.assertEqual(H.classify_input(True, False, 0.99, dump(("runnable", [DET_EDIT]))), "H1")

    def test_h1_rejects_other_states(self):
        for st in ("syscall", "chan receive", "select", "IO wait", "idle", "sleep"):
            self.assertNotEqual(H.classify_input(True, False, 0.99, dump((st, [DET_EDIT]))), "H1", st)

    def test_busy_outside_edited_function_is_h5(self):
        self.assertEqual(H.classify_input(True, False, 0.97, dump(("running", [DET_OTHER, CMD]))), "H5")

    def test_h2(self):
        self.assertEqual(H.classify_input(True, False, 0.03, dump(("chan receive", [DET_OTHER]), ("IO wait", [RUNTIME]))), "H2")

    def test_idle_but_detector_running_is_h5(self):
        self.assertEqual(H.classify_input(True, False, 0.03, dump(("running", [DET_EDIT]))), "H5")

    def test_h3_terminated(self):
        self.assertEqual(H.classify_input(True, True, None, []), "H3")

    def test_middle_cpu_is_h5(self):
        self.assertEqual(H.classify_input(True, False, 0.5, dump(("running", [DET_EDIT]))), "H5")

    def test_first_match_h4_before_h3(self):
        # terminated, but the dump (taken before exit) shows no detector code: H4 wins (order H4, H1, H2, H3, H5)
        self.assertEqual(H.classify_input(True, True, None, dump(("running", [JSON]))), "H4")

    def test_first_match_h1_before_h5_when_extra_goroutines_wait(self):
        g = dump(("running", [DET_EDIT]), ("select", [DET_OTHER]))
        self.assertEqual(H.classify_input(True, False, 0.9, g), "H1")


class ClassifyCandidate(unittest.TestCase):
    def test_two_of_three(self):
        self.assertEqual(H.classify_candidate(True, ["H2", "H1", "H1"]), ("H1", {"H2": 1, "H1": 2}))

    def test_split_is_h5_with_votes(self):
        self.assertEqual(H.classify_candidate(True, ["H1", "H2", "H3"]), ("H5", {"H1": 1, "H2": 1, "H3": 1}))

    def test_build_failure(self):
        self.assertEqual(H.classify_candidate(False, []), ("H4", {}))

    def test_fewer_inputs_need_all(self):
        self.assertEqual(H.classify_candidate(True, ["H1", "H3"])[0], "H5")
        self.assertEqual(H.classify_candidate(True, ["H1", "H1"])[0], "H1")


SRC = """package p

// for { in a comment
func outer(b []byte, n int) int {
	s := "for {"
	total := 0
	for i := 0; i < n; i++ {
		if b[i] > 7 {
			total++
		}
		j := i
		if j == 3 {
			break
		}
	}
	if n > 9 {
		return 0
	}
	for _, c := range b {
		if c == 1 {
			total--
		}
	}
	return total + len(s)
}

func other() int { return 2 }
"""
L = {k: i for i, k in enumerate(SRC.splitlines(), 1)}


def ln(text):
    return next(i for i, line in enumerate(SRC.splitlines(), 1) if line.strip() == text)


class Prescreen(unittest.TestCase):
    def test_enclosing_func(self):
        self.assertEqual(H.enclosing_func(SRC, ln("total := 0")), (4, 25))
        self.assertEqual(H.enclosing_func(SRC, ln("func other() int { return 2 }")), (27, 27))
        self.assertIsNone(H.enclosing_func(SRC, 1))

    def test_for_header(self):
        n = ln("for i := 0; i < n; i++ {")
        r = H.prescreen(SRC, n, "\tfor i := 0; i < n; i++ {", "\tfor i := 0; i < n-1; i++ {")
        self.assertEqual((r["L1"], r["L2"]), (True, False))
        self.assertEqual(r["offset"], n - 4)

    def test_body_compare_with_loop_var(self):
        n = ln("if j == 3 {")   # j is assigned in the body
        r = H.prescreen(SRC, n, "\t\tif j == 3 {", "\t\tif j == 4 {")
        self.assertEqual((r["L1"], r["L2"], r["L3"]), (False, True, True))

    def test_body_compare_without_loop_var(self):
        n = ln("if b[i] > 7 {")
        r = H.prescreen(SRC, n, "\t\tif b[i] > 7 {", "\t\tif b[i] > 8 {")
        self.assertEqual((r["L2"], r["L3"]), (True, True))   # i is the header variable
        n2 = ln("if c == 1 {")
        r2 = H.prescreen(SRC, n2, "\t\tif c == 1 {", "\t\tif c == 2 {")
        self.assertEqual((r2["L2"], r2["L3"]), (True, True))   # c is the range variable

    def test_outside_loops(self):
        n = ln("if n > 9 {")
        r = H.prescreen(SRC, n, "\tif n > 9 {", "\tif n > 10 {")
        self.assertEqual((r["L1"], r["L2"], r["L3"]), (False, False, False))

    def test_braces_in_strings_and_comments_ignored(self):
        self.assertEqual(H.enclosing_func(SRC, ln('s := "for {"')), (4, 25))


class Report(unittest.TestCase):
    def test_counts(self):
        rows = [{"class": "H1", "L1": True, "L2": False, "L3": True}, {"class": "H1", "L1": False, "L2": True, "L3": False},
                {"class": "H5", "L1": False, "L2": False, "L3": False}]
        r = H.report(rows)
        self.assertEqual((r["n_candidates"], r["n_classified"]), (3, 3))
        self.assertEqual(r["class_counts"], {"H4": 0, "H1": 2, "H2": 0, "H3": 0, "H5": 1})
        self.assertEqual((r["L1"], r["L2"], r["L3"]), (1, 1, 1))


class CFConditions(unittest.TestCase):
    def test_no_valid_input_is_h5(self):
        self.assertEqual(H.classify_candidate(True, []), ("H5", {"no valid input": 0}))

    def test_fewer_inputs_behaviour_kept(self):
        self.assertEqual(H.classify_candidate(True, ["H3"])[0], "H3")
        self.assertEqual(H.classify_candidate(True, ["H1", "H3"])[0], "H5")

    def test_pick_inputs(self):
        self.assertEqual(H.pick_inputs([4, 9, 11, 30, 31, 60]), [4, 30, 60])   # n 6: indexes 0, 3, 5
        self.assertEqual(H.pick_inputs(list(range(100, 164))), [100, 132, 163])   # n 64: 0, 32, 63
        self.assertEqual(H.pick_inputs([7, 8]), [7, 8])   # n 2: 0, 1, 1
        self.assertEqual(H.pick_inputs([5]), [5])
        self.assertEqual(H.pick_inputs([]), [])

    def test_load_affected_not_used_for_h1_h2(self):
        busy = dump(("running", [DET_EDIT]))
        self.assertEqual(H.classify_input(True, False, 0.97, busy, load_affected=True), "H5")
        idle = dump(("chan receive", [DET_OTHER]))
        self.assertEqual(H.classify_input(True, False, 0.02, idle, load_affected=True), "H5")
        self.assertEqual(H.classify_input(True, True, None, [], load_affected=True), "H3")
        self.assertEqual(H.classify_input(True, False, 0.97, dump(("running", [JSON])), load_affected=True), "H4")

    def test_opaque_files_and_report_refusal(self):
        rows = [{"id8": "a1", "class": "H1", "evidence": [{"file": "x_wire.go", "where": "x_wire.go and y.go"}], "L1": True},
                {"id8": "b2", "class": "H5", "evidence": [{"file": "y.go"}]}]
        with self.assertRaises(ValueError):
            H.report(rows)
        new, fmap = H.opaque_files(rows)
        self.assertEqual(fmap, {"x_wire.go": "f01", "y.go": "f02"})
        self.assertEqual(new[0]["evidence"][0], {"file": "f01", "where": "f01 and f02"})
        r = H.report(new)
        self.assertEqual((r["n_candidates"], r["n_classified"]), (2, 2))
        self.assertNotIn(".go", repr(r))

    def test_report_not_rebuilt_and_header(self):
        rows = [{"id8": "a1", "class": "H1"}, {"id8": "b2", "class": "not rebuilt"}]
        r = H.report(rows)
        self.assertEqual((r["n_candidates"], r["n_classified"], r["not_rebuilt"]), (2, 1, ["b2"]))
        self.assertIn("is not 'infinite'", r["header"])
        self.assertIn("not changed after seeing counts", r["header"])
        self.assertIn("is not \"infinite\"", H.__doc__)


class TimeoutSummaryLine(unittest.TestCase):
    def test_timeout_summary_text_from_a_synthetic_ledger(self):
        import json
        import subprocess
        import tempfile
        rec = {"kind": "verification", "payload": {"stage": "replay_timeout", "gap": "GSECRET", "candidate_id": "cid1",
                                                   "replay_timeout": {"seconds": 300}}}
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "run.jsonl")
            with open(path, "w") as f:
                f.write(json.dumps(rec) + "\n" + json.dumps(rec) + "\n")
            text = H.timeout_summary_text(path)
            out = subprocess.run([sys.executable, "-B", H.__file__, "--timeout-summary", path], capture_output=True, text=True)
        self.assertIn("g01", text)
        self.assertIn("600", text)
        self.assertNotIn("GSECRET", text)
        self.assertNotIn("cid1", text)
        self.assertEqual((out.returncode, out.stdout.strip()), (0, text))


class SelfTest(unittest.TestCase):
    def test_self_test(self):
        H.self_test()


if __name__ == "__main__":
    unittest.main()
