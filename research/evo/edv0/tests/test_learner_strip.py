"""VS-1 --learner-strip (dev-only): after the knockouts, the learner's clone loses the removed family's expected outputs and its
descriptions (whole_family.py strip, plus doc lines and list items naming it in full_docs mode); a manifest lists every changed
path with its sha before and after; run_start gets counts only and nothing when the flag is off."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from run import dev_run as DR   # noqa: E402
import test_candidate_hook as CH   # noqa: E402

FILES = {
    "migration/fixtures/cases.json": json.dumps({"cases": [{"id": "datagram/fooproto/a", "expected": "fooproto"},
                                                           {"id": "datagram/alpha/a", "expected": "alpha"}]}),
    "migration/CAPABILITIES.json": json.dumps({"families": {"fooproto": {"x": 1}, "alpha": {"x": 2}}}),
    "PROTOCOLS.md": "# Protocols\n- alpha: first\n- fooproto: smart plugs on 9999\n- beta: second\n",
    "tools/matrix.py": 'SYMMETRIC = frozenset(("alpha", "fooproto", "beta"))\n',
    "go/engine/a.go": "package engine\n\nvar hints = map[string]bool{\"fooproto\": true}\n",
    "go/engine/b.go": "package engine\n",
}


def make_tree():
    d = tempfile.mkdtemp()
    clone = os.path.join(d, "clone")
    for rel, text in FILES.items():
        p = os.path.join(clone, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            f.write(text)
    spec = os.path.join(d, "spec.json")
    with open(spec, "w") as f:
        json.dump({"set": "wf-t", "family": "fooproto", "identifiers": ["foop"], "ops": []}, f)
    return d, clone, spec


class LearnerStrip(unittest.TestCase):
    def test_full_docs_strips_outputs_and_descriptions_with_a_manifest(self):
        d, clone, spec = make_tree()
        before = DR.tree_hashes(clone)
        info = DR.learner_strip(clone, spec, "full_docs", d)
        after = DR.tree_hashes(clone)
        with open(os.path.join(clone, "migration/fixtures/cases.json")) as f:
            self.assertEqual([c["id"] for c in json.load(f)["cases"]], ["datagram/alpha/a"])
        with open(os.path.join(clone, "PROTOCOLS.md")) as f:
            self.assertEqual(f.read(), "# Protocols\n- alpha: first\n- beta: second\n")
        with open(os.path.join(clone, "tools/matrix.py")) as f:
            self.assertEqual(f.read(), 'SYMMETRIC = frozenset(("alpha", "beta"))\n')
        with open(os.path.join(clone, "migration/CAPABILITIES.json")) as f:
            self.assertEqual(json.load(f), {"families": {"alpha": {"x": 2}}})
        self.assertEqual(after["go/engine/a.go"], before["go/engine/a.go"])   # Go keeps the bare label (vocabulary)
        with open(os.path.join(d, "learner_strip.json")) as f:
            man = json.load(f)
        self.assertEqual(sorted(man["changed"]), ["PROTOCOLS.md", "migration/CAPABILITIES.json", "migration/fixtures/cases.json",
                                                  "tools/matrix.py"])
        for rel, (b, a) in man["changed"].items():
            self.assertEqual((b, a), (before[rel], after[rel]))
        self.assertEqual(man["unchanged"], 2)
        self.assertEqual(man["report"]["residue_after_strip"], {"go/engine/a.go": 1})
        self.assertEqual({k: info[k] for k in ("files_changed", "files_deleted", "files_unchanged", "residue_files")},
                         {"files_changed": 4, "files_deleted": 0, "files_unchanged": 2, "residue_files": 1})
        self.assertNotIn("fooproto", json.dumps(info))   # run_start gets counts and shas only

    def test_full_mode_keeps_docs(self):
        d, clone, spec = make_tree()
        DR.learner_strip(clone, spec, "full", d)
        with open(os.path.join(clone, "PROTOCOLS.md")) as f:
            self.assertIn("fooproto", f.read())

    def test_run_start_records_counts_only_when_on(self):
        t = CH.CandidateHook()
        _, plain = t._run()
        _, on = t._run(learner_strip={"mode": "full_docs", "files_changed": 4})
        rs = [p for p in on if p.get("stage") == "run_start"][0]
        self.assertEqual(rs.pop("learner_strip"), {"mode": "full_docs", "files_changed": 4})
        self.assertEqual(plain, on)
        self.assertNotIn("learner_strip", [p for p in plain if p.get("stage") == "run_start"][0])

    def test_repin_is_passed_through_and_recorded_only_when_on(self):
        from dev_gaps import whole_family as WF
        seen = []
        real = WF.strip

        def fake(spec, tree, go_only=False, repin=False, **kw):
            seen.append((go_only, repin))
            return real(spec, tree, go_only=go_only)
        WF.strip = fake
        try:
            d, clone, spec = make_tree()
            off = DR.learner_strip(clone, spec, "full", d)
            with open(os.path.join(d, "learner_strip.json")) as f:
                man_off = json.load(f)
            d2, clone2, spec2 = make_tree()
            on = DR.learner_strip(clone2, spec2, "full", d2, repin=True)
            with open(os.path.join(d2, "learner_strip.json")) as f:
                man_on = json.load(f)
        finally:
            WF.strip = real
        self.assertEqual(seen, [(False, False), (False, True)])
        self.assertNotIn("repin_pack", off)          # off: run_start and manifest keys unchanged (byte-identical)
        self.assertNotIn("repin_pack", man_off)
        self.assertIs(on.pop("repin_pack"), True)
        self.assertIs(man_on.pop("repin_pack"), True)
        self.assertEqual(sorted(on), sorted(off))
        self.assertEqual(sorted(man_on), sorted(man_off))

    def test_repin_flag_needs_learner_strip(self):
        argv = sys.argv
        sys.argv = ["dev_run.py", "--work", os.path.join(tempfile.mkdtemp(), "w"), "--traffic", "x", "--holdout", "x", "--cand-cap", "64",
                    "--learner-strip-repin-pack"]
        try:
            with self.assertRaises(SystemExit) as e:
                DR.main()
        finally:
            sys.argv = argv
        self.assertIn("--learner-strip-repin-pack needs --learner-strip", str(e.exception))


if __name__ == "__main__":
    unittest.main()
