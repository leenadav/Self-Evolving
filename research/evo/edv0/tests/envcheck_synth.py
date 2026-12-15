"""Environment checks for SYNTH-1, run by hand (unittest discovery does not collect this file):

  SYNTH_DEV_TRAFFIC=<dev set 1 traffic file> python3 -B tests/envcheck_synth.py

It needs an input that is not in this repository: the dev set 1 traffic file (project files, never in the public repo). A missing input FAILS here; nothing is skipped."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from run import synth_select as SS


class PinnedTraffic(unittest.TestCase):
    def test_pinned_file_and_seed(self):
        rows = SS.load_dev_traffic(os.environ["SYNTH_DEV_TRAFFIC"])
        self.assertEqual(SS.split_seed(rows), SS.DEV_SPLIT_SEED)


if __name__ == "__main__":
    unittest.main()
