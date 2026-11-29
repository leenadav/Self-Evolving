"""The frozen pipeline hash (FROZEN_PAIR.md in m2_pipeline/). A code change needs a new freeze revision there."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "m2_pipeline"))
import a2  # noqa: E402

FROZEN = "2c8ae3cfe7d1ad9a6e42a0f0d52c0047a5ce0956c5565fe231e14a524a91cd0d"


class TestFrozen(unittest.TestCase):
    def test_frozen_hash(self):
        self.assertEqual(a2.pipeline_sha256(), FROZEN)


if __name__ == "__main__":
    unittest.main()
