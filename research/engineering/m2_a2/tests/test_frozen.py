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


    def test_system_json_program_sha256(self):
        """SYSTEM.json declares the harness tree hash of exactly the included files."""
        import json
        import tempfile
        eng = os.path.dirname(HERE)
        sys.path.insert(0, os.path.join(eng, "arm_harness"))
        import harness_v2
        from arm_harness import tree_sha
        decl = json.load(open(os.path.join(HERE, "SYSTEM.json")))
        dst = os.path.join(tempfile.mkdtemp(), "p")
        harness_v2.copy_program(HERE, dst, decl["program_include"])
        self.assertEqual(tree_sha(dst), decl["program_sha256"])
        self.assertEqual(decl["pipeline_sha256"], FROZEN)


if __name__ == "__main__":
    unittest.main()
