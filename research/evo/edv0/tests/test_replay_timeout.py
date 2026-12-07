"""A candidate build whose dev replay hangs is a failed, charged check for that candidate, never a crash of the run
(DK5 second harness run, 7 Dec: an uncaught subprocess.TimeoutExpired in dev_verify ended the loop with rc 1)."""
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adapter.protocol import adapter as A  # noqa: E402
from adapter.protocol import build as B  # noqa: E402
from adapter.protocol import frames as FR  # noqa: E402
from adapter.protocol import observe as OB  # noqa: E402
from run import edv0 as E  # noqa: E402


INPUT = FR.encode("tcp", [("C", b"x")])   # a well-formed evo-input, so the replay subprocess is really started


def planted_adapter(d):
    """A bare ProtocolAdapter over one staged input whose anchor projection is cached and whose candidate is a planted
    executable that never answers (it sleeps far past the replay timeout)."""
    ad = A.ProtocolAdapter.__new__(A.ProtocolAdapter)
    ad.workdir, ad.costs, ad.built, ad.local_go_test = d, [], {}, "off"
    os.makedirs(os.path.join(d, "obs"))
    ad.meta = [{"input_id": "i1", "label": "identified x", "expected": None, "labelled": True}]
    ad.by_id = {"i1": ad.meta[0]}
    ad._input_bytes = lambda iid: INPUT
    anchor = os.path.join(d, "anchor")
    with open(anchor, "w") as f:
        f.write("anchor build stand-in\n")
    with open(os.path.join(d, "obs", B.sha_file(anchor) + ".json"), "w") as f:
        json.dump({"i1": "!unknown"}, f)
    ad.current_build = lambda: anchor
    hang = os.path.join(d, "hanging_artifact")
    with open(hang, "w") as f:
        f.write("#!/bin/sh\nsleep 60\n")
    os.chmod(hang, os.stat(hang).st_mode | stat.S_IXUSR)
    with open(OB.content_for(hang), "w") as f:      # the content pack a real build carries beside its artifact
        f.write("{}")
    ad.replay_timeout_s = 1          # the planted build hangs for 60 s; the test waits 1 s instead of the real 300 s
    return ad, hang


class ReplayTimeout(unittest.TestCase):
    def test_planted_hanging_artifact_really_times_out_in_observe(self):
        with tempfile.TemporaryDirectory() as d:
            _, hang = planted_adapter(d)
            with self.assertRaises(subprocess.TimeoutExpired):
                OB.project_bytes(hang, [("i1", INPUT)], timeout=1)

    def test_dev_verify_turns_the_hang_into_a_failed_check(self):
        with tempfile.TemporaryDirectory() as d:
            ad, hang = planted_adapter(d)
            gap = {"gap_id": "g", "input_cluster": {"input_ids": ["i1"]}}
            for go in (False, True):
                dv = ad.dev_verify(hang, gap, run_go_test=go)
                self.assertEqual(dv["verdict"], "UNKNOWN")
                self.assertEqual(dv["label"], "replay timeout")
                self.assertFalse(dv["replay_pass"])
                self.assertFalse(dv["authorizes"])
                self.assertEqual(dv["trace"]["replay_timeout"]["seconds"], 1)
                self.assertEqual(dv["trace"]["inputs"], 1)
                self.assertFalse(E.Run.submittable(dv))      # never reaches the gate
            # nothing was cached for the hanging build, so a later replay is tried again rather than read from a stale cache
            self.assertFalse(os.path.exists(os.path.join(d, "obs", B.sha_file(hang) + ".json")))

    def test_projections_without_a_hang_are_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            ad, _ = planted_adapter(d)
            self.assertEqual(ad.projections(ad.current_build()), {"i1": "!unknown"})
            self.assertEqual(A.ProtocolAdapter.replay_timeout_s, 300)   # the timeout value itself is not changed


if __name__ == "__main__":
    unittest.main()
