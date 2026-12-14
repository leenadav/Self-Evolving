"""Environment checks for SYNTH-1, run by hand (unittest discovery does not collect this file):

  PROFILE1_DIR=<dir of the shared compile.py> SYNTH_DEV_TRAFFIC=<dev set 1 traffic file> python3 -B tests/envcheck_synth.py

They need inputs that are not in this repository: the shared profile/1 compiler (PR #489, until it merges) and the dev set 1
traffic file (project files, never in the public repo). A missing input FAILS here; nothing is skipped."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from test_synth import SY, holds, msg, rec

from run import synth_select as SS

sys.path.insert(0, os.environ["PROFILE1_DIR"])
import compile as P1


class AgainstTheSharedCompiler(unittest.TestCase):
    def test_profiles_are_canonical_and_agree_with_the_structure(self):
        msgs = [msg(1), msg(2, b"abcdef"), msg(3), msg(1)[:-1], b"\x00" + msg(1)[1:], msg(1) + b"z", b"", b"\xa5"]
        for cand in SY.candidates([rec(transport=("tcp", "udp"))]):
            doc, dropped = SY.to_profile("synthetic-proto", cand)
            self.assertEqual(dropped, [])
            can = P1.canonical(doc)
            for t in ("udp",):     # UDP: whole datagram (TCP frames per clause, checked by the compiler's own tests)
                for m in msgs:
                    want = any(all(holds(p, t, m) for p in cl) for cl in cand["clauses"])
                    self.assertEqual(bool(P1.matches(can, t, m)), want, (cand["rank"], m.hex()))


class PinnedTraffic(unittest.TestCase):
    def test_pinned_file_and_seed(self):
        rows = SS.load_dev_traffic(os.environ["SYNTH_DEV_TRAFFIC"])
        self.assertEqual(SS.split_seed(rows), SS.DEV_SPLIT_SEED)


if __name__ == "__main__":
    unittest.main()
