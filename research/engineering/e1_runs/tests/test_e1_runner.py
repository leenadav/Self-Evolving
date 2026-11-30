"""Self-tests of e1_runner.py: safe extraction, one-tree isolation, config shape. No Go and no real tree needed."""
import io, json, os, sys, tarfile, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import e1_runner as R


def archive(members):
    p = os.path.join(tempfile.mkdtemp(), "t.tar.gz")
    with tarfile.open(p, "w:gz") as tf:
        for name, kind, data in members:
            ti = tarfile.TarInfo(name)
            if kind == "file":
                ti.size = len(data)
                tf.addfile(ti, io.BytesIO(data))
            elif kind == "sym":
                ti.type, ti.linkname = tarfile.SYMTYPE, data
                tf.addfile(ti)
            elif kind == "dev":
                ti.type = tarfile.CHRTYPE
                tf.addfile(ti)
    return p


class Extract(unittest.TestCase):
    def test_plain_tree_extracts(self):
        d = os.path.join(tempfile.mkdtemp(), "x")
        t = R.safe_extract(archive([("go/go.mod", "file", b"module x\n"), ("go/a/b.go", "file", b"package b\n")]), d)
        self.assertTrue(os.path.isfile(os.path.join(t, "go", "go.mod")))

    def test_refuses_escapes_git_symlink_out_and_devices(self):
        for m in ([("../evil", "file", b"x")], [("/abs", "file", b"x")], [("a/.git/config", "file", b"x")],
                  [("l", "sym", "/etc/passwd")], [("d/l", "sym", "../../outside")], [("dev", "dev", b"")]):
            with self.assertRaises(R.Refuse, msg=str(m)):
                R.safe_extract(archive(m), os.path.join(tempfile.mkdtemp(), "x"))


class Isolation(unittest.TestCase):
    def work(self, other=False):
        w = os.path.realpath(tempfile.mkdtemp())
        os.makedirs(os.path.join(w, "targets", "tree"))
        eng = {"target_source": w + "/targets/tree/src", "executor": {"argv": [w + "/targets/tree/bin/engine", "{input}"]},
               "inputs": w + "/inputs/index.jsonl", "references": {"tests_docs": {"path": w + "/targets/tree/src"}}}
        if other:
            eng["references"]["spec"] = {"path": "/mnt/project-files/gko_v3_release_e1/tree_02"}
        json.dump(eng, open(os.path.join(w, "targets", "tree", "engine.json"), "w"))
        return w

    def args(self, w):
        class A:
            work, go, others = w, None, None
        return A

    def test_clean_engine_passes_and_foreign_path_fails(self):
        self.assertEqual(R.check_isolation(self.args(self.work())), 0)
        self.assertEqual(R.check_isolation(self.args(self.work(other=True))), 1)


class Config(unittest.TestCase):
    def cfg(self, system, ref, refs):
        w = os.path.realpath(tempfile.mkdtemp())
        os.makedirs(os.path.join(w, "targets", "tree"))
        json.dump({"references": refs}, open(os.path.join(w, "targets", "tree", "engine.json"), "w"))

        class A:
            work, reference_arm, program_dir, program_sha256, seed = w, ref, "research/engineering", "x", 0
            budget = '{"wall_seconds": 1}'
            other_work = ["/tmp/other_w"]
        A.system = system
        old, buf = sys.stdout, io.StringIO()
        sys.stdout = buf
        try:
            R.run_config(A)
        finally:
            sys.stdout = old
        return json.loads(buf.getvalue())

    def test_non_decisive_one_arm_one_engine(self):
        c = self.cfg("A0", "R-none", {"tests_docs": {"path": "/w"}})
        self.assertFalse(c["decisive"])
        self.assertEqual(len(c["arms"]), 1)
        self.assertNotIn("m2_pipeline/*.py", c["arms"][0]["program_include"])
        for p in ("/mnt/project-files", "/mnt/project-files/gko_v3_release_e1", "/tmp/other_w"):
            self.assertIn(p, c["must_be_unreadable"])

    def test_r_all_needs_all_four_references(self):
        with self.assertRaises(R.Refuse):
            self.cfg("A2", "R-all", {"tests_docs": {"path": "/w"}})


class Eacces(unittest.TestCase):
    @unittest.skipUnless(os.geteuid() == 0 and __import__("shutil").which("setpriv"), "needs root and setpriv")
    def test_private_paths_are_eacces_and_public_is_not(self):
        d = tempfile.mkdtemp()
        os.chmod(d, 0o755)
        priv = os.path.join(d, "priv")
        os.makedirs(priv, mode=0o700)
        os.chmod(priv, 0o700)
        open(os.path.join(priv, "f"), "w").write("x")
        pub = os.path.join(d, "pub")
        open(pub, "w").write("x")
        os.chmod(pub, 0o644)

        class A:
            uid = 64123
            gone = []
            path = [os.path.join(priv, "f")]
        self.assertEqual(R.check_eacces(A), 0)
        A.path = [pub]
        self.assertEqual(R.check_eacces(A), 1)


class ReferencePins(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.d, "spec"))
        for n, c in (("a.md", b"A"), ("b.md", b"B")):
            open(os.path.join(self.d, "spec", n), "wb").write(c)
        open(os.path.join(self.d, "labels.jsonl"), "wb").write(b"L")
        self.eng = {"references": {"labels": {"path": os.path.join(self.d, "labels.jsonl")}, "spec": {"path": os.path.join(self.d, "spec")}, "tests_docs": {"path": self.d}}}
        h = lambda b: __import__("hashlib").sha256(b).hexdigest()
        self.cfg = {"reference_arms": {"R-label": {"files": {"labels/labels.jsonl": h(b"L")}}, "R-spec": {"files": {"spec/a.md": h(b"A"), "spec/b.md": h(b"B")}}, "R-2nd": {"files": {"second_implementation.jsonl": "0" * 64}}}}

    def test_match(self):
        ok, got, bad = R.check_reference_pins(self.eng, "R-label", R.pins_for(self.cfg, "R-label"))
        self.assertTrue(ok, bad)
        ok, got, bad = R.check_reference_pins(self.eng, "R-spec", R.pins_for(self.cfg, "R-spec"))
        self.assertTrue(ok, bad)

    def test_changed_extra_and_missing_files_fail(self):
        open(os.path.join(self.d, "spec", "a.md"), "wb").write(b"X")
        ok, _, bad = R.check_reference_pins(self.eng, "R-spec", R.pins_for(self.cfg, "R-spec"))
        self.assertFalse(ok)
        self.assertIn("spec/a.md", bad[0])
        open(os.path.join(self.d, "spec", "c.md"), "wb").write(b"C")
        ok, _, bad = R.check_reference_pins(self.eng, "R-spec", R.pins_for(self.cfg, "R-spec"))
        self.assertTrue(any("not pinned" in b for b in bad))
        os.remove(os.path.join(self.d, "spec", "b.md"))
        ok, _, bad = R.check_reference_pins(self.eng, "R-spec", R.pins_for(self.cfg, "R-spec"))
        self.assertTrue(any("spec/b.md" in b for b in bad))

    def test_r_none_has_no_files_and_r_all_unions_pins(self):
        self.assertEqual(R.reference_file_shas(self.eng, "R-none"), {})
        self.assertEqual(sorted(R.pins_for(self.cfg, "R-all")), ["labels/labels.jsonl", "second_implementation/second_implementation.jsonl", "spec/a.md", "spec/b.md"])
        self.assertEqual(R.pins_for(self.cfg, "R-none"), {})


if __name__ == "__main__":
    unittest.main()
