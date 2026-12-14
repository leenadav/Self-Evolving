"""--replay-call-cap (dev-only opt-in, SELECTED-ON from the g05 census): the cap is per replay CALL (a chunk of up to 400 inputs) of the dev
check, nothing else. Spy tests on observe.project_bytes and a static check of every call site in the adapter."""
import ast
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from adapter.protocol import adapter as A   # noqa: E402
from adapter.protocol import observe as OB   # noqa: E402
import test_replay_timeout as RT   # noqa: E402


class CallCap(unittest.TestCase):
    def _spy(self, ad, art, **kw):
        seen = []
        real = A.OB.project_bytes
        A.OB.project_bytes = lambda artifact, items, timeout=300, raw=None: seen.append(timeout) or {i: "!unknown" for i, _ in items}
        try:
            ad.projections(art, **kw)
        finally:
            A.OB.project_bytes = real
        return seen

    def test_flag_off_the_dev_check_replay_uses_300(self):
        with tempfile.TemporaryDirectory() as d:
            ad, hang = RT.planted_adapter(d)
            del ad.replay_timeout_s   # the class default, as in a real run
            self.assertIsNone(A.ProtocolAdapter.replay_call_cap)
            self.assertEqual(self._spy(ad, hang), [300])

    def test_flag_on_only_a_call_that_passes_the_cap_gets_it(self):
        with tempfile.TemporaryDirectory() as d:
            ad, hang = RT.planted_adapter(d)
            del ad.replay_timeout_s
            ad.replay_call_cap = 20
            self.assertEqual(self._spy(ad, hang), [300])   # a plain projections() call (M1, observations, per_family) ignores the flag
        with tempfile.TemporaryDirectory() as d2:   # a fresh cache, so the replay really runs again
            ad2, hang2 = RT.planted_adapter(d2)
            del ad2.replay_timeout_s
            ad2.replay_call_cap = 20
            self.assertEqual(self._spy(ad2, hang2, call_cap=20), [20])
            self.assertEqual(A.ProtocolAdapter.replay_timeout_s, 300)   # the default itself is untouched

    def test_flag_on_a_hanging_call_is_the_same_failed_check(self):
        with tempfile.TemporaryDirectory() as d:
            ad, hang = RT.planted_adapter(d)
            del ad.replay_timeout_s
            ad.replay_call_cap = 1   # the planted build sleeps 60 s
            dv = ad.dev_verify(hang, {"gap_id": "g", "input_cluster": {"input_ids": ["i1"]}}, run_go_test=False)
            self.assertEqual((dv["verdict"], dv["label"], dv["replay_pass"], dv["authorizes"]), ("UNKNOWN", "replay timeout", False, False))
            self.assertEqual(dv["trace"]["replay_timeout"]["seconds"], 1)   # the only record difference with the flag on: seconds = the cap

    def test_dev_verify_passes_the_cap_to_both_its_projections_and_nothing_else_does(self):
        """Spy on projections(): with the flag on, dev_verify passes call_cap=C for the anchor and the candidate."""
        with tempfile.TemporaryDirectory() as d:
            ad, hang = RT.planted_adapter(d)
            del ad.replay_timeout_s
            ad.replay_call_cap = 20
            ad.go_packages, ad.go_subset = [], None
            seen = []
            ad.projections = lambda art, call_cap=None: seen.append(call_cap) or {"i1": "!unknown"}
            ad.dev_verify(hang, {"gap_id": "g", "input_cluster": {"input_ids": ["i1"]}}, run_go_test=False)
            self.assertEqual(seen, [20, 20])
            seen.clear()
            ad.replay_call_cap = None
            ad.dev_verify(hang, {"gap_id": "g", "input_cluster": {"input_ids": ["i1"]}}, run_go_test=False)
            self.assertEqual(seen, [None, None])   # flag off: nothing is passed

    def test_callers_of_projections_are_listed_and_only_dev_verify_passes_the_cap(self):
        """Every caller of projections() in the adapter and the runner, by enclosing function. A new caller fails this test."""
        found = []
        for rel in (("adapter", "protocol", "adapter.py"), ("run", "dev_run.py")):
            tree = ast.parse(open(os.path.join(os.path.dirname(HERE), *rel)).read())
            for fn in [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
                for n in ast.walk(fn):
                    if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "projections":
                        found.append((rel[-1], fn.name, any(k.arg == "call_cap" for k in n.keywords)))
        # nested functions are walked once per enclosing function: dedupe by (file, function name, passes)
        got = sorted(set(found))
        want = sorted([("adapter.py", "observations", False), ("adapter.py", "per_family", False), ("adapter.py", "observe", False),
                       ("adapter.py", "dev_verify", True), ("dev_run.py", "check", False), ("dev_run.py", "holdout_check", False)])   # check is nested in holdout_check
        self.assertEqual(got, want)
        src = open(os.path.join(os.path.dirname(HERE), "adapter", "protocol", "adapter.py")).read().split("\n")
        verify = [l for l in src if "OB.project_bytes" in l and "call_cap" in l]
        self.assertEqual(len(verify), 1)   # the one project_bytes call that takes the cap lives in projections()
        # the default timeout stays 300; HANG-3's chunk_caps / chunk_walls default to None (off)
        self.assertEqual(OB.run_cases.__defaults__, (300, None, None))


if __name__ == "__main__":
    unittest.main()
