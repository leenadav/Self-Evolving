"""ACQ-METRICS on synthetic ledgers: per-gap labels, charges, meters (only when present), tallies, CPU seconds, name-blind output."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import acq_metrics as A   # noqa: E402


def charge(gap, kind, meters=None):
    p = {"stage": "charge", "gap": gap, "kind": kind, "check_n": 1, "cap": 64}
    if meters is not None:
        p["meters"] = meters
    return {"kind": "verification", "payload": p}


def attempt(gap, **kw):
    p = {"stage": "attempt", "gap": gap, "outcome": "dev:invalid", "n_candidates": 10,
         "tally": {"built": 4, "dev_invalid": 3, "replay_timeout": 1, "budget_exhausted": True},
         "cpu_s": 10.0, "acquisition_cpu_s": 8.0, "discovery_cpu_s": 2.0}
    p.update(kw)
    return {"kind": "verification", "payload": p}


class AcqMetrics(unittest.TestCase):
    def test_without_meters_nothing_is_estimated(self):
        rows = A.summarize([charge("GA", "m1_observation"), charge("GA", "candidate_verified"), attempt("GA")])
        w = rows["g01"]
        self.assertEqual((w["charges"], w["metered"], w["meters"]["replays"]), ({"m1_observation": 1, "candidate_verified": 1}, False, 0))
        self.assertEqual((w["n_candidates"], w["tally"], w["cpu_s"]), (10, {"built": 4, "dev_invalid": 3, "replay_timeout": 1}, 10.0))
        text = A.render(rows)
        self.assertIn("replays n/a", text)
        self.assertIn("charged_checks=2", text)
        self.assertIn("cpu_seconds=10.0", text)
        self.assertIn("wall time: not recorded", text)
        self.assertNotIn("wall seconds", text)

    def test_with_meters_and_two_gaps(self):
        rows = A.summarize([charge("GA", "candidate_verified", {"builds": 1, "replays": 64, "observed_values": 64}),
                            charge("GA", "candidate_verified", {"builds": 1, "replays": 64, "observed_values": 64}),
                            attempt("GA"), charge("GB", "m1_observation"), attempt("GB", outcome="triage:x", n_candidates=None, tally=None)])
        self.assertEqual(list(rows), ["g01", "g02"])
        self.assertEqual((rows["g01"]["meters"], rows["g01"]["metered"]), ({"builds": 2, "replays": 128, "observed_values": 128}, True))
        self.assertEqual((rows["g02"]["outcome"], rows["g02"]["tally"]), ("triage:x", {}))
        self.assertIn("replays 128 builds 2 flows(observed_values) 128", A.render(rows))

    def test_render_is_name_blind(self):
        text = A.render(A.summarize([charge("GSECRETNAME", "m1_observation"), attempt("GSECRETNAME")]))
        self.assertNotIn("GSECRETNAME", text)

    def test_empty_and_malformed(self):
        self.assertEqual(A.summarize([{}, {"payload": None}, {"payload": {"stage": "charge"}}]), {})


if __name__ == "__main__":
    unittest.main()
