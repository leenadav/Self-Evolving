"""--replay-call-cap (dev-only opt-in, SELECTED-ON from the g05 census): the cap is per replay CALL (a chunk of up to 400 inputs) of the dev
check, nothing else. Spy tests on observe.project_bytes and a static check of every call site in the adapter."""
import os
import re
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
    def _spy(self, ad, art):
        seen = []
        real = A.OB.project_bytes
        A.OB.project_bytes = lambda artifact, items, timeout=300, raw=None: seen.append(timeout) or {i: "!unknown" for i, _ in items}
        try:
            ad.projections(art)
        finally:
            A.OB.project_bytes = real
        return seen

    def test_flag_off_the_dev_check_replay_uses_300(self):
        with tempfile.TemporaryDirectory() as d:
            ad, hang = RT.planted_adapter(d)
            del ad.replay_timeout_s   # the class default, as in a real run
            self.assertIsNone(A.ProtocolAdapter.replay_call_cap)
            self.assertEqual(self._spy(ad, hang), [300])

    def test_flag_on_the_dev_check_replay_gets_the_cap(self):
        with tempfile.TemporaryDirectory() as d:
            ad, hang = RT.planted_adapter(d)
            del ad.replay_timeout_s
            ad.replay_call_cap = 20
            self.assertEqual(self._spy(ad, hang), [20])
            self.assertEqual(A.ProtocolAdapter.replay_timeout_s, 300)   # the default itself is untouched

    def test_flag_on_a_hanging_call_is_the_same_failed_check(self):
        with tempfile.TemporaryDirectory() as d:
            ad, hang = RT.planted_adapter(d)
            del ad.replay_timeout_s
            ad.replay_call_cap = 1   # the planted build sleeps 60 s
            dv = ad.dev_verify(hang, {"gap_id": "g", "input_cluster": {"input_ids": ["i1"]}}, run_go_test=False)
            self.assertEqual((dv["verdict"], dv["label"], dv["replay_pass"], dv["authorizes"]), ("UNKNOWN", "replay timeout", False, False))
            self.assertEqual(dv["trace"]["replay_timeout"]["seconds"], 1)   # the only record difference with the flag on: seconds = the cap

    def test_only_the_dev_check_call_site_reads_the_cap(self):
        """Every call site of run_cases / project_bytes in the adapter: which timeout it passes (static, so a new site cannot slip in)."""
        src = open(os.path.join(os.path.dirname(HERE), "adapter", "protocol", "adapter.py")).read().split("\n")
        uses = [(i + 1, l.strip()) for i, l in enumerate(src) if "replay_call_cap" in l and not l.strip().startswith("#")]
        self.assertEqual(len(uses), 2, uses)   # the class attribute and projections()
        self.assertIn("replay_call_cap or self.replay_timeout_s", uses[1][1])
        sites = [l.strip() for l in src if re.search(r"OB\.(run_cases|project_bytes)\(|\"replay[\w]*\", OB\.project_bytes", l)]
        capped = [l for l in sites if "replay_call_cap" in l]
        self.assertEqual(len(capped), 1)
        for l in sites:   # every other site keeps its own timeout (300, 60 or replay_timeout_s)
            if l not in capped:
                self.assertNotIn("replay_call_cap", l)
        self.assertEqual(OB.run_cases.__defaults__, (300,))


if __name__ == "__main__":
    unittest.main()
