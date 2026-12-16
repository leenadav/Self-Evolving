"""Counts must include collateral changes even when an old answer was wrong."""
import unittest


class OpenReplay(unittest.TestCase):
    def test_unpinned_program_is_never_applied(self):
        from run.open_replay import prepare_patch
        with self.assertRaisesRegex(ValueError, 'pinned'):
            prepare_patch('library_register', 'unreviewed', None, None, None, None)

    def test_full_comparison(self):
        from run.open_replay import compare
        labels = ['target', 'target', 'control', 'other']
        base = ['identified target', 'identified target', 'identified control', '!unknown']
        gap = ['!unsupported', '!unsupported', 'identified control', '!unknown']
        result = compare(labels, 'target', base, gap,
                         ['identified target', '!unknown', 'identified target', '!malformed'])
        self.assertEqual(result['restored'], 1)
        self.assertEqual(result['other_changed'], 2)
        self.assertEqual(result['new_false_targets'], 1)
        self.assertEqual(result['different_from_base'], 3)
        self.assertEqual(result['other_different_from_base'], 2)
        self.assertEqual(result['other_restored'], 0)
        fixed = compare(labels, 'target', base, gap[:3] + ['!unsupported'], base)
        self.assertEqual(fixed['other_restored'], 1)
        self.assertEqual(fixed['other_different_from_base'], 0)
        with self.assertRaises(ValueError):
            compare(labels, 'target', base, gap, gap[:3] + [None])
        with self.assertRaises(ValueError):
            compare(labels, 'target', base, gap, gap[:-1])
        with self.assertRaises(ValueError):
            compare(labels, 'target', base, gap, gap[:3] + ['!error'])
