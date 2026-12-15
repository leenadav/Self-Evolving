"""Counted-setting rules for --synth auto (CF C1, C3, C5, Q1; 15 Dec): refusals, structured synth_in fields, the cap."""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
from core import store as S   # noqa: E402
from run import edv0 as E   # noqa: E402
from run import synth_loop as SL   # noqa: E402
import test_candidate_hook as TH   # noqa: E402
import test_edv0_run as TR   # noqa: E402


class Isolated(object):
    timeout_s = 60
    kind = "isolated"


def dev_run(*extra):
    t = tempfile.mkdtemp()
    args = [sys.executable, "-B", os.path.join(ROOT, "run", "dev_run.py"), "--work", os.path.join(t, "w"), "--traffic", os.devnull,
            "--holdout", os.devnull, "--cand-cap", "1"] + list(extra)
    r = subprocess.run(args, capture_output=True, text=True, timeout=120)
    return r.returncode, (r.stdout + r.stderr).strip().splitlines()[-1:]


class CountedCli(unittest.TestCase):
    """Each refusal fires before any work (the run never starts)."""

    def refused(self, needle, *extra):
        rc, last = dev_run(*extra)
        self.assertNotEqual(rc, 0)
        self.assertTrue(last and needle in last[0], (extra, last))

    def test_after_and_first_refused(self):
        for order in ("after", "first"):
            self.refused("allows only 'auto'", "--gate", "isolated", "--synth", order, "--infer-structure")
            self.refused("allows only 'auto'", "--e2e1-protocols-md", os.devnull, "--synth", order, "--infer-structure")

    def test_auto_needs_isolated_gate(self):
        self.refused("needs --gate isolated", "--e2e1-protocols-md", os.devnull, "--synth", "auto", "--infer-structure",
                     "--dev-projection", "engine")

    def test_engine_iff_auto(self):
        self.refused("if and only if", "--gate", "isolated", "--synth", "auto", "--infer-structure")
        self.refused("if and only if", "--gate", "isolated", "--dev-projection", "engine")

    def test_structure_reading_without_auto_refused(self):
        self.refused("only with --synth auto", "--gate", "isolated", "--infer-structure")

    def test_auto_needs_structure(self):
        self.refused("needs --infer-structure", "--gate", "isolated", "--synth", "auto", "--dev-projection", "engine",
                     "--structure-source", "staged")

    def test_auto_needs_the_traffic_pin(self):
        """F4 (FREEZE-ALLOW-1): a counted --synth auto run pins its own --traffic file (path + sha) for STRUCT-0."""
        base = ("--gate", "isolated", "--synth", "auto", "--dev-projection", "engine", "--infer-structure", "--structure-source", "staged")
        self.refused("needs --structure-traffic-pin", *base)
        self.refused("must be the run's --traffic", *(base + ("--structure-traffic-pin", "/x/other.jsonl", "0" * 64)))
        self.refused("--structure-traffic-pin needs --infer-structure", "--structure-traffic-pin", os.devnull, "0" * 64)

    def test_pin_is_a_realpath_and_matches_the_traffic_bytes(self):
        """CF (a): the pin path is given as its realpath (F1 compares it literally). M1/CF (b): --traffic hashes to the pin."""
        import hashlib
        base = ("--gate", "isolated", "--synth", "auto", "--dev-projection", "engine", "--infer-structure", "--structure-source", "staged")
        d = tempfile.mkdtemp()
        f = os.path.realpath(os.path.join(d, "f_dev.jsonl"))
        with open(f, "w") as h:
            h.write('{"hex": "00", "label": "x", "transport": "tcp"}\n')
        with open(f, "rb") as h:
            sha = hashlib.sha256(h.read()).hexdigest()
        link = os.path.join(d, "link.jsonl")
        os.symlink(f, link)
        for needle, extra in (("does not hash", ("--traffic", f, "--structure-traffic-pin", f, "0" * 64)),
                              ("as its realpath", ("--traffic", f, "--structure-traffic-pin", link, sha))):
            self.refused(needle, *(base + extra))


class CountedRun(unittest.TestCase):
    setUp = TR.EDv0Toy.setUp
    _run = TH.CandidateHook._run

    def test_run_refusals_with_the_isolated_gate(self):
        for order in ("after", "first"):
            with self.assertRaises(ValueError):
                E.Run(self.ad, Isolated(), self.log, cand_cap=40, synth=order, dev_projection="engine")
        with self.assertRaises(ValueError):
            E.Run(self.ad, Isolated(), self.log, cand_cap=40, synth="auto")
        with self.assertRaises(ValueError):
            E.Run(self.ad, Isolated(), self.log, cand_cap=40, dev_projection="engine")
        r = E.Run(self.ad, Isolated(), self.log, cand_cap=40, synth="auto", dev_projection="engine", gate_worst_case_s=30)
        self.assertEqual((r.synth, r.dev_projection), ("auto", "engine"))   # the one allowed pairing

    def test_structured_fields_and_recompute(self):
        self.setUp()
        run = E.Run(self.ad, self.gate, self.log, cand_cap=40, synth="auto")
        kn = [{"kind": "structure", "payload": {"target": "t1"}}]
        run._target_answered = lambda t: 0
        f = run.synth_facts(kn, 2)
        self.assertEqual(f, {"n_targets": 1, "n_candidates": 2, "n_answered": 0})
        self.assertEqual(E.Run.auto_order(f), "first")
        for g in ({"n_targets": 2, "n_candidates": 2, "n_answered": 0}, {"n_targets": 1, "n_candidates": 0, "n_answered": 0},
                  {"n_targets": 1, "n_candidates": 2, "n_answered": 1}, {"n_targets": 1, "n_candidates": 2, "n_answered": None}):
            self.assertEqual(E.Run.auto_order(g), "after", g)
        self.assertEqual(run.synth_facts(kn, 0)["n_answered"], None)

    def fake(self, n):
        def cands(ft, kn, cap=6):
            out = []
            for k in range(n):
                d = self.ad.apply_text_edit("detect.go", "b[1] == 0x02 {", "b[1] == 0x02 " + " " * (k + 1) + "{")
                if d is not None:
                    out.append({"candidate_id": "s_fake%d" % k, "template": "synth", "meta": {}, "diff": d})
            return out, {"records": 1, "candidates": len(out), "refused": [], "abstain": None}
        return cands

    def test_synth_in_record_carries_the_counts(self):
        orig = SL.candidates
        SL.candidates = self.fake(1)
        try:
            _, recs = self._run(synth="auto")
        finally:
            SL.candidates = orig
        ins = [p for p in recs if p.get("stage") == "synth_in"]
        self.assertTrue(ins)
        for p in ins:
            self.assertEqual(set(p) >= {"n_targets", "n_candidates", "n_answered", "order", "synth_flag"}, True)
            self.assertEqual(p["order"], E.Run.auto_order(p))   # the record recomputes to its own order

    def test_first_does_not_lift_the_cap(self):
        orig = SL.candidates
        SL.candidates = self.fake(6)
        try:
            self.setUp()
            E.Run(self.ad, self.gate, self.log, cand_cap=3, synth="first").run(max_rounds=10, need=99)
        finally:
            SL.candidates = orig
        recs = [r["payload"] for r in S.read_records(self.log)]
        orders = [p for p in recs if p.get("stage") == "order" and any(x[0].startswith("s_fake") for x in p["order"])]
        self.assertTrue(orders)
        self.assertTrue(all(o["order"][0][0].startswith("s_fake") for o in orders))
        charged = [p for p in recs if p.get("stage") == "charge"]
        by_gap = {}
        for p in charged:
            by_gap[p.get("gap")] = max(by_gap.get(p.get("gap"), 0), p.get("check_n", 0))
        self.assertTrue(by_gap)
        self.assertTrue(all(p.get("cap") == 3 for p in charged))
        self.assertTrue(all(n <= 3 for n in by_gap.values()), by_gap)

    def test_structure_read_record_in_staged_mode_only(self):
        for source, want in (("staged", True), (None, False)):
            self.setUp()
            orig = self.ad.acquire
            log = {}

            def acquire(m1, orig=orig, log=log, source=source):
                log[m1.get("gap_id")] = dict({"status": "ok", "n_rows_read": 3, "rows_read_messages_sha256": "a" * 64,
                                              "rows_read_labelled_sha256": "b" * 64, "n_rows_left_out": 1},
                                             **({"source": source} if source else {}))
                return orig(m1)
            self.ad.acquire, self.ad.structure_log = acquire, log
            E.Run(self.ad, self.gate, self.log, cand_cap=3).run(max_rounds=2, need=99)
            got = [r["payload"] for r in S.read_records(self.log) if r["payload"].get("stage") == "structure_read"]
            self.assertEqual(bool(got), want, source)
            for p in got:
                self.assertEqual((p["n_rows_read"], p["n_rows_left_out"], p["rows_read_labelled_sha256"]), (3, 1, "b" * 64))
                self.assertTrue(p["gap"])


if __name__ == "__main__":
    unittest.main()
