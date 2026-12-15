"""v8 freeze tooling: the trace operator's pure parts and the read-diff copy (no gate, no root needed)."""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import trace_operator as T   # noqa: E402


def args(**kw):
    a = T.parser().parse_args(["run", "--base", "e5c0f90", "--cand-cap", "64", "--gate-worst-case-s", "10", "--gate-timeout-s", "20"])
    for k, v in kw.items():
        setattr(a, k, v)
    return a


class RunArgv(unittest.TestCase):
    def test_fixed_options_and_passthrough(self):
        argv = T.run_argv("/top/code", "/top/root", "v8", args(run_arg=["--meters", "--threshold-search=off"]))
        self.assertEqual(argv[0], "/top/code/v8_entry.py")
        i = argv.index("--cand-cap")
        self.assertEqual(argv[i + 1], "64")
        self.assertEqual(argv[argv.index("--expect-cand-cap") + 1], "64")
        self.assertEqual(argv[argv.index("--gate") + 1], "isolated")
        self.assertEqual(argv[argv.index("--base") + 1], "e5c0f90")
        self.assertEqual(argv[argv.index("--work") + 1], "/top/root/learner/v8")
        self.assertEqual(argv[-2:], ["--meters", "--threshold-search=off"])

    def test_cap_is_required(self):
        with self.assertRaises(SystemExit):
            T.run_argv("/c", "/r", "v8", args(cand_cap=None))

    def test_operator_owned_options_cannot_be_passed_through(self):
        for bad in (["--cand-cap=200"], ["--gate", "stub"], ["--labels=withheld"], ["--base=352b00c"]):
            with self.assertRaises(SystemExit):
                T.run_argv("/c", "/r", "v8", args(run_arg=bad))

    def test_parser_accepts_dash_values_with_equals(self):
        a = T.parser().parse_args(["run", "--run-arg=--meters", "--run-arg=--loc-widen=none"])
        self.assertEqual(a.run_arg, ["--meters", "--loc-widen=none"])


class Forbidden(unittest.TestCase):
    def test_present_and_absent(self):
        with tempfile.TemporaryDirectory() as td:
            os.makedirs(os.path.join(td, "a", "b"))
            open(os.path.join(td, "a", "b", "f.json"), "w").close()
            self.assertEqual(T.forbidden_present(td, ["a/b/f.json", "a/missing", "# comment", ""]), ["a/b/f.json"])
            self.assertEqual(T.forbidden_present(td, ["a/b"]), ["a/b"])

    def test_escaping_paths_refused(self):
        for p in ("/etc/passwd", "../x", "a/../../x"):
            with self.assertRaises(SystemExit):
                T.forbidden_present("/tmp", [p])

    def test_provision_refuses_planted_forbidden_file(self):
        """CF 14 Dec: provision on a prepared top whose clone holds a planted forbidden file must refuse, before any gate
        call (gate_mod is never reached: --gate points nowhere) and without creating the gate root."""
        with tempfile.TemporaryDirectory() as td:
            clone = os.path.join(td, "op", "clone")
            os.makedirs(os.path.join(clone, "migration", "fixtures"))
            open(os.path.join(clone, "migration", "fixtures", "planted.json"), "w").write("{}")
            lst = os.path.join(td, "forbid.txt")
            open(lst, "w").write("# custody list\nmigration/fixtures/planted.json\nnot/there\n")
            a = T.parser().parse_args(["provision", "--top", td, "--gate", os.path.join(td, "no-gate"), "--forbid-list", lst,
                                       "--dev-no-scrub"])
            with self.assertRaises(SystemExit) as cm:
                T.provision(a)
            self.assertIn("provision refused: 1 forbidden", str(cm.exception.code))
            self.assertNotIn("planted", str(cm.exception.code))   # counts only: the list may be custody material
            self.assertFalse(os.path.exists(os.path.join(td, "root")))

    def test_forbid_list_file(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as fh:
            fh.write("x/y\n# c\nz\n")
        try:
            a = argparse.Namespace(forbid_clone_path=["q"], forbid_list=fh.name)
            self.assertEqual(T.forbid_list(a), [".git", "q", "x/y", "# c", "z"])
        finally:
            os.unlink(fh.name)


def fake_tool(td, code, out="needles 5 hits 0"):
    p = os.path.join(td, "fake_scrub.py")
    open(p, "w").write("import sys\nprint(%r)\nsys.exit(%d)\n" % (out, code))
    import hashlib
    return p, hashlib.sha256(open(p, "rb").read()).hexdigest()


def scrub_cfg(td, tool, sha, **over):
    cfg = {"tool": tool, "tool_sha256": sha, "control_tree": os.path.join(td, "ctrl"), "cases": os.path.join(td, "cases.json"),
           "labels": ["L1"], "out": os.path.join(td, "hits.json")}
    cfg.update(over)
    p = os.path.join(td, "scrub.json")
    json.dump(cfg, open(p, "w"))
    return p


class Scrub(unittest.TestCase):
    """CF 14 Dec on #483: provision also runs the content scrub SCRUB-1 (with its positive control) and refuses on any hit."""

    def test_argv_has_control_and_labels(self):
        argv = T.scrub_argv({"tool": "t.py", "tool_sha256": "x", "control_tree": "/c", "cases": "/k", "labels": ["A", "B"],
                             "out": "/o", "terms": ["z"], "allowlist": "/a", "window": 16}, "/tree")
        self.assertEqual(argv[3:], ["t.py", "--tree", "/tree", "--control-tree", "/c", "--cases", "/k", "--out", "/o",
                                    "--label", "A", "--label", "B", "--term", "z", "--allowlist", "/a", "--window", "16"])

    def test_missing_control_is_refused(self):
        with self.assertRaises(SystemExit):
            T.scrub_argv({"tool": "t", "tool_sha256": "x", "cases": "/k", "labels": ["A"], "out": "/o"}, "/tree")

    def test_exit_codes(self):
        with tempfile.TemporaryDirectory() as td:
            tool, sha = fake_tool(td, 0)
            self.assertEqual(T.run_scrub(scrub_cfg(td, tool, sha), td), "needles 5 hits 0")
            for code, word in ((1, "traces found"), (2, "positive control failed")):
                tool, sha = fake_tool(td, code)
                with self.assertRaises(SystemExit) as cm:
                    T.run_scrub(scrub_cfg(td, tool, sha), td)
                self.assertIn(word, str(cm.exception.code))

    def test_tool_sha_must_match(self):
        with tempfile.TemporaryDirectory() as td:
            tool, sha = fake_tool(td, 0)
            with self.assertRaises(SystemExit) as cm:
                T.run_scrub(scrub_cfg(td, tool, "0" * 64), td)
            self.assertIn("sha256", str(cm.exception.code))

    def test_provision_without_scrub_is_refused_and_hit_refuses(self):
        with tempfile.TemporaryDirectory() as td:
            os.makedirs(os.path.join(td, "op", "clone"))
            a = T.parser().parse_args(["provision", "--top", td, "--gate", os.path.join(td, "no-gate")])
            with self.assertRaises(SystemExit) as cm:
                T.provision(a)
            self.assertIn("no --scrub-config", str(cm.exception.code))
            tool, sha = fake_tool(td, 1, "name 1 file hit")
            a = T.parser().parse_args(["provision", "--top", td, "--gate", os.path.join(td, "no-gate"),
                                       "--scrub-config", scrub_cfg(td, tool, sha)])
            with self.assertRaises(SystemExit) as cm:
                T.provision(a)
            self.assertIn("traces found", str(cm.exception.code))
            self.assertFalse(os.path.exists(os.path.join(td, "root")))


class RunNeedsScrub(unittest.TestCase):
    """KH condition (a): run refuses without provision's scrub record; a skipped scrub needs --dev-no-scrub at run too."""

    def test_record_required(self):
        with tempfile.TemporaryDirectory() as td:
            os.makedirs(os.path.join(td, "op"))
            with self.assertRaises(SystemExit):
                T.scrub_gate(td, "v8", False)
            open(os.path.join(td, "op", "v8_scrub.txt"), "w").write("NOT RUN: --dev-no-scrub\n")
            with self.assertRaises(SystemExit):
                T.scrub_gate(td, "v8", False)
            self.assertTrue(T.scrub_gate(td, "v8", True).startswith("NOT RUN"))
            open(os.path.join(td, "op", "v8_scrub.txt"), "w").write('{"hits": 0}\n')
            self.assertEqual(T.scrub_gate(td, "v8", False), '{"hits": 0}')

    def test_counted_refuses_skipped_scrub(self):
        with tempfile.TemporaryDirectory() as td:
            os.makedirs(os.path.join(td, "op"))
            open(os.path.join(td, "op", "v8_scrub.txt"), "w").write("NOT RUN: --dev-no-scrub\n")
            with self.assertRaises(SystemExit) as cm:
                T.scrub_gate(td, "v8", False, counted=True)
            self.assertIn("--counted", str(cm.exception.code))
            with self.assertRaises(SystemExit):
                T.scrub_gate(td, "v8", True, counted=True)
            open(os.path.join(td, "op", "v8_scrub.txt"), "w").write('{"hits": 0}\n')
            self.assertEqual(T.scrub_gate(td, "v8", False, counted=True), '{"hits": 0}')

    def test_launch_refuses_before_any_gate_call(self):
        with tempfile.TemporaryDirectory() as td:
            a = args(top=td, gate=os.path.join(td, "no-gate"), dev_no_scrub=False, name="v8")
            with self.assertRaises(SystemExit) as cm:
                T.launch(a, False)
            self.assertIn("no scrub record", str(cm.exception.code))

    def test_git_is_always_forbidden(self):
        with tempfile.TemporaryDirectory() as td:
            os.makedirs(os.path.join(td, ".git"))
            a = argparse.Namespace(forbid_clone_path=None, forbid_list=None)
            self.assertEqual(T.forbidden_present(td, T.forbid_list(a)), [".git"])


class TreeSha(unittest.TestCase):
    def test_equal_copies_and_changes(self):
        with tempfile.TemporaryDirectory() as td:
            a, b = os.path.join(td, "a"), os.path.join(td, "b")
            os.makedirs(os.path.join(a, "d"))
            open(os.path.join(a, "d", "f"), "w").write("x")
            os.symlink("d/f", os.path.join(a, "l"))
            import shutil
            shutil.copytree(a, b, symlinks=True)
            self.assertEqual(T.tree_sha(a), T.tree_sha(b))
            open(os.path.join(b, "d", "f"), "w").write("y")
            self.assertNotEqual(T.tree_sha(a), T.tree_sha(b))
            before = T.tree_sha(a)
            os.rename(os.path.join(a, "d", "f"), os.path.join(a, "d", "g"))   # same bytes, other name
            self.assertNotEqual(T.tree_sha(a), before)


class Mount(unittest.TestCase):
    def test_longest_mount_wins(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as fh:
            fh.write("22 1 8:1 / / rw,relatime shared:1 - ext4 /dev/vda rw\n"
                     "30 22 0:40 / /srv/x/root/learner rw shared:2 - tmpfs none rw,size=2048m\n")
        try:
            self.assertEqual(T.mount_of("/srv/x/root/learner/v8", fh.name)["fstype"], "tmpfs")
            self.assertEqual(T.mount_of("/srv/x/root/other", fh.name)["fstype"], "ext4")
        finally:
            os.unlink(fh.name)


class ReadDiff(unittest.TestCase):
    def test_learner_paths_and_forbidden(self):
        with tempfile.TemporaryDirectory() as td:
            top = "/srv/edv0-t"
            clo = os.path.join(td, "closure.txt")
            add = os.path.join(td, "addendum.txt")
            tr = os.path.join(td, "trace.tsv")
            open(clo, "w").write("# h\n" + "a" * 64 + " research/evo/edv0/run/dev_run.py\n")
            open(add, "w").write("# h\nlauncher | - | sha x | %s/code/v8_entry.py\n" % top)
            open(tr, "w").write("\n".join([
                "%s/code/research/evo/edv0/run/dev_run.py\t62200\tFalse" % top,
                "%s/code/v8_entry.py\t62200\tFalse" % top,
                "%s/root/toolchain/bin/go\t62200\tTrue" % top,
                "%s/code/research/evo/edv0/run/new_mod.py\t62200\tFalse" % top,
                "%s/root/gate/private/h.jsonl\t62200\tFalse" % top,
                "%s/root/cand/x\t-1\tFalse" % top]) + "\n")
            r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "read_diff.py"), tr, "--closure", clo, "--addendum", add,
                                "--top", top], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1, r.stderr)
            out = json.loads(r.stdout)
            self.assertEqual(out["new_learner_paths"], ["%s/code/research/evo/edv0/run/new_mod.py" % top,
                                                        "%s/root/gate/private/h.jsonl" % top])
            self.assertEqual(out["forbidden_learner"], ["%s/root/gate/private/h.jsonl" % top])
            self.assertEqual(out["forbidden_unattributed"], ["%s/root/cand/x" % top])
            self.assertEqual(out["counts"], {"-1": 1, "62200": 5})


class HoldoutScope(unittest.TestCase):
    CFG = {"exclude_file": "/c/ex.json", "exclude_min": 1, "f_label": "fam-tok", "opaque_salt": "s" * 32, "f_holdout_min": 1,
           "neg_min": 1, "dev_min": 1}

    def write(self, d, name, obj):
        p = os.path.join(d, name)
        with open(p, "w") as f:
            json.dump(obj, f)
        return p

    def test_config_keys_are_checked(self):
        d = tempfile.mkdtemp()
        self.assertEqual(T.load_holdout_scope(self.write(d, "ok.json", self.CFG))["f_label"], "fam-tok")
        for bad in ({k: v for k, v in self.CFG.items() if k != "opaque_salt"}, dict(self.CFG, extra=1),
                    dict(self.CFG, opaque_salt="s" * 31)):                  # CF: salt at least 32 characters
            with self.assertRaises(SystemExit):
                T.load_holdout_scope(self.write(d, "bad.json", bad))

    def test_private_criteria_pass_and_leaks_are_refused(self):
        d = tempfile.mkdtemp()
        pub = {"holdout_scope": "v2", "scope_file": "scope.json", "scope_sha256": "a" * 64, "go_test": True}
        self.assertEqual(T.scope_leak_errors(self.write(d, "b.json", pub), self.CFG), [])
        old = dict(pub, opaque_salt="s" * 32, f_label="fam-tok")        # a pre-#513 gate: secrets in the criteria
        errs = T.scope_leak_errors(self.write(d, "b.json", old), self.CFG)
        self.assertTrue(any("opaque_salt" in e for e in errs) and any("f_label value" in e for e in errs), errs)
        hidden = dict(pub, note="ssssssssssssssssssssssssssssssss")   # the salt's text anywhere in the file
        self.assertTrue(any("opaque_salt value" in e for e in T.scope_leak_errors(self.write(d, "b.json", hidden), self.CFG)))
        self.assertTrue(T.scope_leak_errors(self.write(d, "b.json", {"go_test": True}), self.CFG))   # v2 keys missing
        for k in ("exclude_sha256", "holdout_file"):                    # KH: defense in depth
            errs = T.scope_leak_errors(self.write(d, "b.json", dict(pub, **{k: "x"})), self.CFG)
            self.assertEqual(errs, ["criteria carry scope key %s" % k])

    def test_refused_provision_is_void_and_deleted(self):
        top = tempfile.mkdtemp()
        os.makedirs(os.path.join(top, "op"))
        os.makedirs(os.path.join(top, "root", "gate", "criteria"))
        calls = []

        class S:
            @staticmethod
            def deprovision(root):
                calls.append(root)
        self.assertTrue(T.void_root(S, top, "v8", "test"))
        self.assertEqual(calls, [os.path.join(top, "root")])
        self.assertFalse(os.path.exists(os.path.join(top, "root")))
        self.assertIn("root deleted: True", open(os.path.join(top, "op", "v8_VOID.txt")).read())
        with self.assertRaises(SystemExit):                                # a VOID provision never launches
            T.launch(T.parser().parse_args(["rehearse", "--top", top]), True)

    def test_void_root_halts_when_it_cannot_delete(self):
        top = tempfile.mkdtemp()
        os.makedirs(os.path.join(top, "op"))
        os.makedirs(os.path.join(top, "root"))

        class S:
            @staticmethod
            def deprovision(root):
                raise OSError("busy")
        self.assertFalse(T.void_root(S, top, "v8", "test"))
        self.assertTrue(os.path.exists(os.path.join(top, "root", "SUPERVISOR_HALT")))



if __name__ == "__main__":
    unittest.main()
