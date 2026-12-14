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
            a = T.parser().parse_args(["provision", "--top", td, "--gate", os.path.join(td, "no-gate"), "--forbid-list", lst])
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
            self.assertEqual(T.forbid_list(a), ["q", "x/y", "# c", "z"])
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


if __name__ == "__main__":
    unittest.main()
