"""H11: the learner visible-set check (visible_set.py and the operator's use of it). No gate and no namespace are needed:
the probe source is run on a temporary tree, and the operator's probe runner is replaced by a stub."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import trace_operator as T   # noqa: E402
import visible_set as V   # noqa: E402

REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
GATE = os.path.join(REPO, "research", "evo", "gate")


class Tree(unittest.TestCase):
    def setUp(self):
        self.top = tempfile.mkdtemp()
        os.chmod(self.top, 0o755)
        self.root, self.code = os.path.join(self.top, "root"), os.path.join(self.top, "code")
        for d in ("gate/state", "gate/private", "gate/criteria", "broker", "admitted", "view", "lib", "learner/v8/clone", "spool"):
            os.makedirs(os.path.join(self.root, d))
        for p, b in (("gate/criteria/backend.json", b"{}"), ("gate/private/holdout.jsonl", b"h"), ("lib/learner_main.py", b"x"),
                     ("learner/v8/clone/a.go", b"package a")):
            with open(os.path.join(self.root, p), "wb") as f:
                f.write(b)
        os.makedirs(os.path.join(self.code, "data"))
        with open(os.path.join(self.code, "data", "traffic_dev.jsonl"), "wb") as f:
            f.write(b"{}\n")
        for dp, dns, fns in os.walk(self.top):
            os.chmod(dp, 0o755)
            for n in fns:
                os.chmod(os.path.join(dp, n), 0o644)
        os.chmod(os.path.join(self.root, "learner"), 0o777)   # scratch: writable for the learner
        self.exp = V.expected_set(self.root, [self.code], uid=os.getuid(), gid=os.getgid())
        self.mounts = [[p, "tmpfs", "ro", "ro,size=4k,mode=000"] for p in V.hidden_paths(self.root)]

    def tearDown(self):
        shutil.rmtree(self.top)

    def ok(self):
        return {k: list(v) for k, v in self.exp.items()}

    def errs(self, ent, mounts=None):
        return V.compare(self.exp, self.mounts if mounts is None else mounts, ent, self.root, [self.code])


class Builder(Tree):
    def test_expected_set_kinds(self):
        e = self.exp
        self.assertEqual(e[os.path.join(self.root, "gate", "private")][0], "u")       # hidden by wrap()
        self.assertNotIn(os.path.join(self.root, "gate", "private", "holdout.jsonl"), e)
        self.assertEqual(e[os.path.join(self.root, "gate", "criteria", "backend.json")][0], "f")
        self.assertEqual(e[os.path.join(self.code, "data", "traffic_dev.jsonl")][0], "f")
        for anc in ("/" + self.top.strip("/").split("/")[0], self.top):
            self.assertEqual(e[anc][0], "d")
        self.assertTrue(e[os.path.join(self.root, "learner")][2])                       # scratch, writable
        self.assertFalse(e[os.path.join(self.root, "lib")][2])

    def test_unreadable_for_the_uid(self):
        p = os.path.join(self.root, "lib", "learner_main.py")
        os.chmod(p, 0o600)
        e = V.expected_set(self.root, [self.code], uid=os.getuid() + 12345, gid=os.getgid() + 12345)
        self.assertEqual(e[p][0], "u")

    def test_pinned_copies_equal_nsjail(self):
        sys.path.insert(0, GATE)
        import nsjail
        self.assertEqual(tuple(nsjail.SYSTEM_RO), V.SYSTEM_RO)
        with open(os.path.join(GATE, "nsjail.py")) as f:
            self.assertIn('("gate/state", "gate/private", "broker", "admitted")', f.read())


class Compare(Tree):
    def test_equal_passes(self):
        self.assertEqual(self.errs(self.ok()), [])

    def test_extra_path_refused(self):
        ent = self.ok()
        ent["/home/user/protocol-detector/PROTOCOLS.md"] = ["f", "0" * 64, False]
        self.assertTrue(any("extra path" in x for x in self.errs(ent)))

    def test_missing_path_refused(self):
        ent = self.ok()
        del ent[os.path.join(self.code, "data", "traffic_dev.jsonl")]
        self.assertTrue(any("missing" in x for x in self.errs(ent)))

    def test_hash_mismatch_refused(self):
        ent = self.ok()
        ent[os.path.join(self.code, "data", "traffic_dev.jsonl")][1] = "f" * 64
        self.assertTrue(any("mismatch" in x for x in self.errs(ent)))

    def test_writable_code_dir_refused(self):
        ent = self.ok()
        ent[self.code][2] = True
        self.assertTrue(any("writable outside" in x for x in self.errs(ent)))

    def test_forbidden_top_dir_refused(self):
        ent = self.ok()
        ent["/mnt"] = ["d", None, False]
        errs = self.errs(ent)
        self.assertTrue(any("/mnt is visible" in x for x in errs), errs)

    def test_hidden_mounts_must_equal_wrap(self):
        self.assertTrue(any("hidden mounts" in x for x in self.errs(self.ok(), mounts=self.mounts[1:])))


class Probe(Tree):
    def probe(self, start):
        r = subprocess.run([sys.executable, "-I", "-B", "-c", V.PROBE_SRC, start], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_probe_matches_the_builder_on_a_tree(self):
        mounts, ent, errs = V.parse_probe(self.probe(self.code))
        self.assertEqual(errs, [])
        self.assertIsInstance(mounts, list)
        want = {k: v[:2] for k, v in self.exp.items() if k == self.code or k.startswith(self.code + "/")}
        self.assertEqual({k: v[:2] for k, v in ent.items()}, want)

    def test_probe_errors_are_refusals(self):
        out = self.probe(self.code)
        for bad in (out.rsplit("END", 1)[0], out.replace("END ", "END x"), out.rsplit("\n", 2)[0] + "\nEND 999\n",
                    '{"mounts": []}\n["/x","e","PermissionError"]\nEND 1\n', ""):
            self.assertTrue(V.parse_probe(bad)[2], bad[-60:])


class Operator(Tree):
    def setUp(self):
        super().setUp()
        os.makedirs(os.path.join(self.top, "op"))

    def runner(self, entries, exit_code=0, mounts=None):
        lines = [json.dumps({"mounts": self.mounts if mounts is None else mounts})]
        lines += [json.dumps([k] + list(v)) for k, v in entries.items()]
        out = "\n".join(lines) + "\nEND %d\n" % len(entries)
        return lambda: {"exit": exit_code, "attempts": [], "halted": False, "stdout": out}

    def expected_for_learner(self):
        return {k: list(v) for k, v in V.expected_set(self.root, T.code_dirs_of(self.top)).items()}

    def test_record_and_gate(self):
        rec = T.visible_probe(None, GATE, self.top, "v8", runner=self.runner(self.expected_for_learner()))
        self.assertEqual(rec["errors"], [])
        self.assertEqual(T.visible_gate(self.top, "v8", GATE)["expected_sha256"], rec["expected_sha256"])
        with open(os.path.join(self.root, "lib", "new.py"), "w") as f:      # the expected set changed after the probe
            f.write("x")
        with self.assertRaises(SystemExit):
            T.visible_gate(self.top, "v8", GATE)

    def test_failed_probe_is_a_refusal(self):
        rec = T.visible_probe(None, GATE, self.top, "v8", runner=self.runner(self.expected_for_learner(), exit_code=1))
        self.assertTrue(any("did not finish cleanly" in x for x in rec["errors"]))
        with self.assertRaises(SystemExit):
            T.visible_gate(self.top, "v8", GATE)
        rec = T.visible_probe(None, GATE, self.top, "v8", runner=lambda: {"exit": 0, "attempts": [], "stdout": ""})
        self.assertTrue(rec["errors"])

    def test_no_record_and_other_namespace_refused(self):
        with self.assertRaises(SystemExit):
            T.visible_gate(self.top, "v8", GATE)
        T.visible_probe(None, GATE, self.top, "v8", runner=self.runner(self.expected_for_learner()))
        with open(os.path.join(self.root, "NS.json"), "w") as f:            # the namespace configuration changed
            f.write('{"tmp_mb": 1}')
        with self.assertRaises(SystemExit):
            T.visible_gate(self.top, "v8", GATE)

    def test_rehearse_mounts_compare(self):
        T.visible_probe(None, GATE, self.top, "v8", runner=self.runner(self.expected_for_learner()))
        same = json.dumps({"mounts": self.mounts})
        self.assertTrue(T.rehearse_mounts(self.top, "v8", "x\n" + same)["equal"])
        other = json.dumps({"mounts": self.mounts + [["/extra", "tmpfs", "rw", "rw"]]})
        r = T.rehearse_mounts(self.top, "v8", other)
        self.assertFalse(r["equal"])
        self.assertEqual(r["only_launch"], [["/extra", "tmpfs", "rw", "rw"]])
        self.assertFalse(T.rehearse_mounts(self.top, "v8", "truncated {")["equal"])


if __name__ == "__main__":
    unittest.main()
