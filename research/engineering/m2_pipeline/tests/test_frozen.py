"""The frozen pipeline hash (FROZEN_PAIR.md in m2_pipeline/). A code change needs a new freeze revision there."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "m2_pipeline"))
import m2  # noqa: E402

FROZEN = "62abaf5f0103e1f6735df526b2be9caf030fc87d2195bc77b32f199b306a2ddc"


class TestFrozen(unittest.TestCase):
    def test_frozen_hash(self):
        self.assertEqual(m2.pipeline_sha256(), FROZEN)


if __name__ == "__main__":
    unittest.main()
