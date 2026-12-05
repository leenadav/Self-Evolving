"""Threshold search (run/threshold.py): guard parsing, short-circuit-safe probes, proposals, and the driver wiring.
The guard lines are written in the shapes of the open dev knockouts (dev set 1 and dev_knockouts_2); no Go build is run."""
import difflib
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from run import threshold as TS   # noqa: E402

SRC = """package framed

func lifx(data []byte) (*Result, error) {
	if len(data) < 37 {
		return nil, parsing.Malformed("LIFX LAN header requires 36 bytes")
	}
	return ok()
}

func rip(data []byte) (*Result, error) {
	if len(data) < 4 {
		return nil, parsing.Malformed("short")
	}
	command, version := data[0], data[1]
	name, ok := ripCommands[command]
	if !ok || version != 2 {
		return nil, parsing.Unsupported("RIP profile covers request/response of versions 1 and 2")
	}
	return ok()
}

func tacacs(h []byte) error {
			if h[0] != 0xc0 {
				return parsing.Malformed("version")
			}
	return nil
}

func rpc(n int) error {
	if n > 64 {
		return parsing.Malformed("opaque_auth too long")
	}
	if x := f(); x > 3 {
		return parsing.Malformed("side effect")
	}
	return nil
}
"""
LINES = SRC.split("\n")


def line_of(text):
    return next(i + 1 for i, ln in enumerate(LINES) if text in ln)


def unified(path, a, b):
    return "".join(difflib.unified_diff(a.splitlines(True), b.splitlines(True), "a/" + path, "b/" + path))


class TestGuards(unittest.TestCase):
    def test_split_or(self):
        self.assertEqual(TS.split_or("!ok || version != 2"), ["!ok", "version != 2"])
        self.assertEqual(TS.split_or("f(a || b) || x > 1"), ["f(a || b)", "x > 1"])
        self.assertIsNone(TS.split_or("a > 1 && b < 2"))

    def test_eligible(self):
        gs = TS.guards("f.go", LINES, range(1, len(LINES) + 1))
        got = {(g["line"], g["lhs"], g["op"], g["lit"]) for g in gs}
        self.assertIn((line_of("len(data) < 37"), "len(data)", "<", "37"), got)
        self.assertIn((line_of("version != 2"), "version", "!=", "2"), got)
        self.assertIn((line_of("h[0] != 0xc0"), "h[0]", "!=", "0xc0"), got)
        self.assertIn((line_of("n > 64"), "n", ">", "64"), got)
        self.assertFalse(any("f()" in g["lhs"] or ":=" in g["lhs"] for g in gs), "side effects abstain")
        self.assertFalse(any(g["lhs"] == "!ok" for g in gs))

    def test_probe_is_short_circuit_safe(self):
        gs = [g for g in TS.guards("f.go", LINES, range(1, len(LINES) + 1)) if g["lhs"] == "version"]
        new = TS.probe_edits({"f.go": SRC}, gs)["f.go"]
        self.assertIn('if !(!ok) { println("EVOPROBEf_go_%d_1", int64(version)) }' % line_of("version != 2"), new)
        self.assertEqual(len(new.split("\n")), len(LINES) + 1)

    def test_if_init_guard(self):
        src = ["\tif t := kind & 0xfff; t < 1 || t > 4 {", "\t\treturn nil, parsing.Unsupported(\"x\")", "\t}",
               "\tif x := f(); x > 3 {", "\t\treturn nil, parsing.Malformed(\"y\")", "\t}"]
        gs = TS.guards("f.go", src, [1, 4])
        self.assertEqual([(g["init"], g["lhs"], g["op"]) for g in gs], [("t := kind & 0xfff", "t", "<"), ("t := kind & 0xfff", "t", ">")])
        new = TS.probe_edits({"f.go": "\n".join(src)}, gs[1:])["f.go"]
        self.assertIn('if t := kind & 0xfff; !(t < 1) { _ = t; println("EVOPROBEf_go_1_1", int64(t)) }', new)
        self.assertEqual(TS.proposals(gs[1], [7], {})[0][0], "t := kind & 0xfff; t < 1 || t > 7")

    def test_parse_hits(self):
        self.assertEqual(TS.parse_hits("EVOPROBEa_1_0 36\nnoise\nEVOPROBEa_1_0 40\nEVOPROBEb_2_1 -1\n"),
                         {"a_1_0": [36, 40], "b_2_1": [-1]})


class TestProposals(unittest.TestCase):
    def g(self, text):
        return next(g for g in TS.guards("f.go", LINES, [line_of(text)]))

    def test_lower_bound_tight_first(self):
        p = TS.proposals(self.g("len(data) < 37"), [36, 40, 52], {"36": 5, "32": 9, "12": 3})
        self.assertEqual(p[0], ("len(data) < 36", 36, "bound"))
        self.assertEqual([v for _, v, _ in p[1:]], [32, 12])

    def test_upper_bound(self):
        p = TS.proposals(self.g("n > 64"), [108, 20], {"400": 2, "256": 9, "64": 30, "100": 4})
        self.assertEqual(p[0][:2], ("n > 108", 108))
        self.assertEqual([v for _, v, _ in p[1:]], [256, 400])

    def test_value_set_in_or_chain(self):
        p = TS.proposals(self.g("version != 2"), [1, 2, 2], {})
        self.assertEqual(p, [("!ok || (version != 1 && version != 2)", [1, 2], "value_set")])

    def test_value_set_whole_condition_and_hex(self):
        p = TS.proposals(self.g("h[0] != 0xc0"), [0xc0, 0xc1], {})
        self.assertEqual(p, [("h[0] != 0xc0 && h[0] != 0xc1", [0xc0, 0xc1], "value_set")])

    def test_single_value_also_replaces(self):
        p = TS.proposals(self.g("h[0] != 0xc0"), [0xc1], {})
        self.assertEqual([c for c, _, _ in p], ["h[0] != 0xc0 && h[0] != 0xc1", "h[0] != 0xc1"])

    def test_consistent_guard_proposes_nothing(self):
        self.assertEqual(TS.proposals(self.g("len(data) < 37"), [37, 50], {"36": 1}), [])


class FakeAd(object):
    def __init__(self):
        self.meta = [{"input_id": "g1", "label": "identified lifx-lan"}, {"input_id": "p2", "label": "identified lifx-lan"},
                     {"input_id": "n3", "label": "!malformed"}]
        self.by_id = {m["input_id"]: m for m in self.meta}

    def _gap_ids(self, m1):
        return ["g1"]


class TestSearch(unittest.TestCase):
    def test_search_end_to_end_with_fake_runner(self):
        site = {"path": "f.go", "start_line": 1, "end_line": len(LINES)}
        calls = []

        def runner(diff, ids):
            calls.append(ids)
            self.assertIn("EVOPROBE", diff)
            pid = "f_go_%d_0" % line_of("len(data) < 37")
            return {"g1": "EVOPROBE%s 36\n" % pid, "p2": "EVOPROBE%s 44\n" % pid}
        out, info = TS.search(FakeAd(), [site], {}, {"36": 1}, lambda p: SRC, unified, runner=runner)
        self.assertEqual(calls, [["g1", "p2"]], "positives: gap inputs + same-label inputs, never the negatives")
        self.assertTrue(info["probe_built"])
        self.assertEqual(len(info["probe_diff_sha256"]), 64)
        self.assertEqual(info["violated"], 1)
        self.assertEqual(out[0]["new"].strip(), "if len(data) < 36 {")

    def test_guard_that_rejects_correct_positives_is_not_suspect(self):
        site = {"path": "f.go", "start_line": 1, "end_line": len(LINES)}
        lifx, rpc = "f_go_%d_0" % line_of("len(data) < 37"), "f_go_%d_0" % line_of("n > 64")

        def runner(diff, ids):   # rpc's guard rejects the gap input AND the correct positive: another path, not proposed
            return {"g1": "EVOPROBE%s 36\nEVOPROBE%s 99\n" % (lifx, rpc), "p2": "EVOPROBE%s 44\nEVOPROBE%s 80\n" % (lifx, rpc)}
        out, info = TS.search(FakeAd(), [site], {}, {}, lambda p: SRC, unified, runner=runner)
        self.assertEqual({e["line"] for e in out}, {line_of("len(data) < 37")})

    def test_inputs_of_another_gap_are_not_correct_positives(self):
        """One knockout can split its inputs into two M1 gaps; the other gap's inputs are broken too, so they must not
        count as correctly handled positives that clear the guard of suspicion."""
        site = {"path": "f.go", "start_line": 1, "end_line": len(LINES)}
        pid = "f_go_%d_0" % line_of("len(data) < 37")

        def runner(diff, ids):
            return {"g1": "EVOPROBE%s 36\n" % pid, "p2": "EVOPROBE%s 36\n" % pid}
        ad = FakeAd()
        out, _ = TS.search(ad, [site], {}, {}, lambda p: SRC, unified, runner=runner)
        self.assertEqual(out, [], "p2 looks correctly handled: not suspect")
        ad.report = {"gaps": [{"input_cluster": {"input_ids": ["g1"]}}, {"input_cluster": {"input_ids": ["p2"]}}]}
        out, info = TS.search(ad, [site], {}, {}, lambda p: SRC, unified, runner=runner)
        self.assertEqual({e["line"] for e in out}, {line_of("len(data) < 37")})
        self.assertEqual(info["other_gap_inputs"], 1)

    def test_withheld_labels_choose_no_probe_input(self):
        calls = []
        site = {"path": "f.go", "start_line": 1, "end_line": len(LINES)}
        TS.search(FakeAd(), [site], {}, {}, lambda p: SRC, unified, runner=lambda d, ids: calls.append(ids) or {}, labels="withheld")
        self.assertEqual(calls, [["g1"]], "withheld: gap inputs only, no same-label input")
        self.assertEqual(TS.positives(FakeAd(), {}), ["g1", "p2"])

    def test_no_eligible_guard_spends_nothing(self):
        out, info = TS.search(FakeAd(), [{"path": "f.go", "start_line": 1, "end_line": 2}], {}, {}, lambda p: SRC, unified,
                              runner=lambda d, i: self.fail("no probe without a guard"))
        self.assertEqual((out, info["probe_built"]), ([], False))


class DriverWiring(unittest.TestCase):
    """On the toy of test_edv0_run (no rejecting guard), the flag adds a logged, free search and changes nothing else."""

    def run_toy(self, **kw):
        import tempfile
        from core import store as S
        from run import edv0 as E, gate_client as G
        sys.path.insert(0, HERE)
        import test_edv0_run as T
        work = tempfile.mkdtemp()
        ad = T.ToyAdapter(T.SRC, T.traffic(1), work)
        log = os.path.join(work, "run.jsonl")
        s = E.Run(ad, G.LocalGateStub(lambda req: (True, "ok")), log, cand_cap=40, seed=0, **kw).run(max_rounds=10)
        return s, [r["payload"] for r in S.read_records(log)]

    def test_default_off_and_flag_on_agree_on_the_toy(self):
        s0, recs0 = self.run_toy()
        s1, recs1 = self.run_toy(threshold_search=True)
        self.assertFalse(any(p.get("stage") == "threshold_search" for p in recs0), "off by default")
        ts = [p for p in recs1 if p.get("stage") == "threshold_search"]
        self.assertTrue(ts and all(p["eligible"] == 0 and not p["probe_built"] for p in ts))
        self.assertFalse(any(p.get("stage") == "charge" and p.get("kind") == "probe" for p in recs1), "no probe, no charge")
        self.assertEqual((s0["streak"], len(s0["admitted"])), (s1["streak"], len(s1["admitted"])))


class ProbeTriage(unittest.TestCase):
    """probe_triage waives only the sample floor, only when the probe certifies a suspect term, and logs it."""

    def make(self, **kw):
        import tempfile
        from run import edv0 as E, gate_client as G
        sys.path.insert(0, HERE)
        import test_edv0_run as T
        work = tempfile.mkdtemp()
        ad = T.ToyAdapter(T.SRC, T.traffic(1), work)
        ad.evidence = lambda m1: {"n_samples": 2, "has_structure": True, "spec_supports": True}
        run = E.Run(ad, G.LocalGateStub(lambda req: (True, "ok")), os.path.join(work, "run.jsonl"), cand_cap=40, **kw)
        run.cur = {"gap": "G1"}
        return run

    def test_waiver_needs_a_suspect_term(self):
        from core import triage as TR
        fake = {"path": "f.go", "line": 3, "probe": {"term": 0}}
        run = self.make(threshold_search=True, probe_triage=True)
        run._threshold_search = lambda gap, m1, lib: ([fake], {})
        self.assertEqual(TR.triage(run.evidence({"id": "G1", "m1": {}}))[0], "missing_capability")
        self.assertTrue(any(r["payload"].get("stage") == "triage_probe_waiver" for r in run.store.read()))
        run2 = self.make(threshold_search=True, probe_triage=True)
        run2._threshold_search = lambda gap, m1, lib: ([], {})
        self.assertEqual(TR.triage(run2.evidence({"id": "G1", "m1": {}}))[0], "insufficient_evidence")
        run3 = self.make(threshold_search=True)
        run3._threshold_search = lambda gap, m1, lib: self.fail("off by default")
        self.assertEqual(TR.triage(run3.evidence({"id": "G1", "m1": {}}))[0], "insufficient_evidence")


if __name__ == "__main__":
    unittest.main()
