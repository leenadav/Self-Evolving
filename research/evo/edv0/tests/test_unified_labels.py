"""The confirmation-draw labels of the format field (core v1.1): one per (format, build). python3 -B tests/test_unified_labels.py"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from adapter.format.config import CONFIG, confirm_label
from core.engine import Config


class T(unittest.TestCase):
    def test_format_label_differs_per_format_and_build(self):
        ls = {confirm_label(f, b) for f in ("png", "gif") for b in range(3)}
        self.assertEqual(len(ls), 6); self.assertEqual(confirm_label("png", 2), "format confirm png 2")

    def test_k0_config_sha_does_not_carry_a_label(self):
        self.assertNotIn("confirm_label", Config(**CONFIG).as_dict())


if __name__ == "__main__":
    unittest.main()
