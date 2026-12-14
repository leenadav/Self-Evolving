"""dev_run.py --knockout-patch (stub gate): D0 from unified-diff knockouts as SYSTEM's run/dev_run.py builds it, so the arms
can run a patch-set dev set (e.g. DK5). Absent: the builtin set-1 path, unchanged."""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import dev_run as D   # noqa: E402

SYSTEM_DEV_RUN = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "evo", "edv0", "run", "dev_run.py"))
BASE = {"go/a.go": "package a\n\nconst X = 1\nconst Y = 2\n", "go/b.go": "package b\n\nvar Z = 3\n"}
KO = {"ko-x": {"file": "go/a.go", "old": "const X = 1", "new": "const X = 9"}}


CALLS = []


def materialize(dest, repo=None, *base):
    CALLS.append(base)
    for rel, src in BASE.items():
        p = os.path.join(dest, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            f.write(src)


def read_tree(d):
    out = {}
    for dp, _, fns in os.walk(d):
        for n in fns:
            p = os.path.join(dp, n)
            with open(p) as f:
                out[os.path.relpath(p, d)] = f.read()
    return out


def write_patch(d, name, rel, old, new):
    """A unified diff made by diff(1) from the base file, as a patch-set knockout file is."""
    a, b = os.path.join(d, "a_" + name), os.path.join(d, "b_" + name)
    with open(a, "w") as f:
        f.write(BASE[rel])
    with open(b, "w") as f:
        f.write(BASE[rel].replace(old, new))
    r = subprocess.run(["diff", "-u", "--label", "a/" + rel, "--label", "b/" + rel, a, b], capture_output=True, text=True)
    p = os.path.join(d, name)
    with open(p, "w") as f:
        f.write(r.stdout)
    return p


class KnockoutPatch(unittest.TestCase):
    def test_absent_keeps_the_builtin_set_path(self):
        with tempfile.TemporaryDirectory() as d:
            clone = os.path.join(d, "clone")
            D.build_d0(clone, None, KO, [], materialize)
            self.assertEqual(read_tree(clone), dict(BASE, **{"go/a.go": BASE["go/a.go"].replace("const X = 1", "const X = 9")}))

    def test_patches_replace_the_builtin_set(self):
        with tempfile.TemporaryDirectory() as d:
            p1 = write_patch(d, "k1.patch", "go/a.go", "const Y = 2", "const Y = 7")
            p2 = write_patch(d, "k2.patch", "go/b.go", "var Z = 3", "var Z = 4")
            clone = os.path.join(d, "clone")
            D.build_d0(clone, None, KO, [p1, p2], materialize)
            self.assertEqual(read_tree(clone), {"go/a.go": BASE["go/a.go"].replace("const Y = 2", "const Y = 7"),
                                                "go/b.go": BASE["go/b.go"].replace("var Z = 3", "var Z = 4")})

    def test_a_patch_that_does_not_apply_stops_the_run(self):
        with tempfile.TemporaryDirectory() as d:
            p = write_patch(d, "k1.patch", "go/a.go", "const Y = 2", "const Y = 7")
            clone = os.path.join(d, "clone")
            D.build_d0(clone, None, KO, [p], materialize)
            with self.assertRaises(SystemExit):           # applied twice: --forward refuses the reversed hunk
                D.build_d0(os.path.join(d, "clone2"), None, KO, [p, p], materialize)

    def test_same_patch_command_as_systems_dev_run(self):
        """Parity with SYSTEM's run/dev_run.py D0: the same patch(1) invocation, so the same tree for the same patches."""
        cmd = '["patch", "-p1", "--forward", "--batch", "-s", "-d", clone, "-i", os.path.abspath(pf)]'
        with open(SYSTEM_DEV_RUN) as f:
            self.assertIn(cmd, f.read())
        with open(D.__file__) as f:
            self.assertIn(cmd, f.read())

    def test_base_is_passed_to_materialize_as_system_does_and_absent_keeps_the_old_call(self):
        """Owner finding F1: SYSTEM's dev_run materializes D0 at --base; absent, the call is the old two-argument one."""
        with tempfile.TemporaryDirectory() as d:
            del CALLS[:]
            D.build_d0(os.path.join(d, "c1"), None, KO, [], materialize)
            D.build_d0(os.path.join(d, "c2"), None, KO, [], materialize, "e5c0f90")
            self.assertEqual(CALLS, [(), ("e5c0f90",)])
        with open(SYSTEM_DEV_RUN) as f:
            self.assertIn("CL.materialize(clone, a.repo, a.base)", f.read())

    def test_refused_with_the_isolated_gate(self):
        argv = ["--arm", "FRESH-M2", "--edv0", "x", "--traffic", "t", "--work", "w", "--cap", "1", "--salt", "s", "--seed", "0",
                "--cand-cap", "1", "--m2-max-candidates", "1", "--out", "o", "--gate", "isolated"]
        for extra in (["--knockout-patch", "k.patch"], ["--base", "e5c0f90"]):
            with self.assertRaises(SystemExit) as cm:
                D.main(argv + extra)
            self.assertIn("are for --gate stub", str(cm.exception))


class PlanComparePatchSets(unittest.TestCase):
    """plan_compare builds D0 with dev_run.build_d0, so a patch-set dev set (DK5, dk3) is compared on the same tree as the arms
    and SYSTEM's dev_run build it. Absent flags: the builtin set-1 call, as before."""

    def _d0_args(self, extra):
        import plan_compare as PC
        seen = []

        class Stop(Exception):
            pass

        def fake_build_d0(*args):
            seen.append(args)
            raise Stop()
        old = (PC.S.load_system, PC.D.build_d0)
        PC.S.load_system = lambda *a, **k: None
        PC.D.build_d0 = fake_build_d0
        sys.path.insert(0, os.path.dirname(os.path.dirname(SYSTEM_DEV_RUN)))
        try:
            with tempfile.TemporaryDirectory() as d:
                argv = ["--edv0", "x", "--repo", "r", "--traffic", "t", "--work", d, "--out", os.path.join(d, "o.json"),
                        "--seed", "0", "--cand-cap", "40"] + extra
                with self.assertRaises(Stop):
                    PC.main(argv)
        finally:
            PC.S.load_system, PC.D.build_d0 = old
            sys.path.pop(0)
        return seen[0]

    def test_absent_flags_keep_the_builtin_set_call(self):
        args = self._d0_args([])
        self.assertEqual((args[1], args[3], args[5]), ("r", [], None))
        self.assertTrue(args[2])                     # the builtin KNOCKOUTS

    def test_patches_and_base_reach_build_d0_in_order(self):
        args = self._d0_args(["--knockout-patch", "a.patch", "--knockout-patch", "b.patch", "--base", "e5c0f90"])
        self.assertEqual((args[3], args[5]), (["a.patch", "b.patch"], "e5c0f90"))


if __name__ == "__main__":
    unittest.main()
