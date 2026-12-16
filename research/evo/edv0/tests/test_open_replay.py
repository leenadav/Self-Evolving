"""Counts must include collateral changes even when an old answer was wrong."""
import unittest


class OpenReplay(unittest.TestCase):
    def test_unpinned_program_is_never_applied(self):
        from run.open_replay import prepare_patch
        with self.assertRaisesRegex(ValueError, 'pinned'):
            prepare_patch('library_register', 'unreviewed', None, None, None, None)

    def test_knockout_is_compared_with_intact_controls(self):
        from run.open_replay import gap_summary
        result = gap_summary(['target', 'control'], 'target', ['identified target', '!unknown'],
                             ['!unsupported', 'identified target'])
        self.assertEqual(result['hits'], [1, 0])
        self.assertEqual(result['other_changed'], 1)
        self.assertEqual(result['new_false_targets'], 1)

    def test_static_scope_and_guards(self):
        from run.open_replay import check_patch, synth_loop
        src = 'go/internal/clock/clock.go'

        def change(path, condition):
            return synth_loop._unified(path, '\tif len(data) < 37 {\n', '\tif ' + condition + ' {\n')

        self.assertEqual(check_patch(change(src, 'len(data) < 36')), [src])
        for path, cond in [('go/other.go', 'ok'), ('go/internal/parsertest/helpers.go', 'ok'),
                           (src, 'testing.Testing()'), (src, 'len(data) < 0')]:
            with self.subTest(path=path, condition=cond), self.assertRaises(ValueError):
                check_patch(change(path, cond))

    def test_replay_context(self):
        import os
        import tempfile
        from pathlib import Path
        from run.open_replay import replay_context
        with tempfile.TemporaryDirectory() as tmp:
            old = os.getcwd(), os.environ.copy(), tempfile.tempdir
            with replay_context(Path(tmp), {'TMPDIR': tmp}):
                self.assertEqual(Path.cwd(), Path(tmp).resolve())
                self.assertEqual(dict(os.environ), {'TMPDIR': tmp})
                self.assertEqual(tempfile.gettempdir(), tmp)
        self.assertEqual((os.getcwd(), dict(os.environ), tempfile.tempdir), old)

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
