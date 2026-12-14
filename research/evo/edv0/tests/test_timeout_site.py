"""--timeout-site (HANG-2, dev-only, record-only): static AST facts about where a timed-out candidate edit sits.

Synthetic Go sources only (no detector file, family name or constant). Checks: the region / loop kind / depth / enclosing
function of edits in every loop part and outside any loop; unified-diff and toy-edit span reading; a forced helper failure is
{"error": ...} and never raises or changes the run; flag off writes no new key (key sets and whole ledgers); flag on adds only
the edit_site key and the run_start key; nothing in run/, core/, the adapter or the harness reads the key."""
import difflib
import inspect
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
EDV0 = os.path.dirname(HERE)
sys.path.insert(0, EDV0)
sys.path.insert(0, HERE)
from core import store as S   # noqa: E402
from dev_gaps import ledger_norm as LN   # noqa: E402
from run import edv0 as E, timeout_site as TSITE   # noqa: E402
import test_edv0_run as TR   # noqa: E402

GO = """package synth

type T struct{ n int }

func Body(b []byte) int {
	s := 0
	for i := 0; i < len(b); i++ {
		s += int(b[i]) * 3
	}
	return s
}

func Cond(b []byte) int {
	i := 0
	for i < len(b)-7 {
		i += 2
	}
	return i
}

func (t *T) Post(b []byte) int {
	for i := 0; i < len(b); i += 5 {
		t.n++
	}
	return t.n
}

func Ranged(xs []int) int {
	s := 0
	for _, x := range xs[1:] {
		s += x + 11
	}
	return s
}

func Bare(b []byte) int {
	i := 0
	for {
		if i >= len(b) {
			return i
		}
		i += 13
	}
}

func NoLoop(b []byte) bool {
	return len(b) > 17
}

func Nested(b []byte) int {
	s := 0
	for i := 0; i < 2; i++ {
		for j := 0; j < len(b); j++ {
			s += j * 19
		}
	}
	return s
}

func Lit(b []byte) func() int {
	for i := 0; i < 3; i++ {
		_ = i
	}
	return func() int { return len(b) + 23 }
}

func InLitLoop(b []byte) int {
	n := 0
	for i := 0; i < 4; i++ {
		f := func() int { return 29 }
		n += f()
	}
	return n
}
"""


def unified(path, a, b):
    return "".join(difflib.unified_diff(a.splitlines(True), b.splitlines(True), "a/" + path, "b/" + path))


def one_edit(old, new):
    """A unified diff that replaces the unique text `old` in GO with `new`."""
    assert GO.count(old) == 1, old
    return unified("x/synth.go", GO, GO.replace(old, new, 1))


def test_goroot():
    """The adapter's pinned Go when present (a dev machine); otherwise the CI runner's Go from setup-go (the helper is standard
    library only, so any recent Go builds it). No Go at all fails the tests: it is not a skip."""
    from adapter.protocol import build as B
    try:
        return B.goroot()
    except RuntimeError:
        go = shutil.which("go")
        if not go:
            raise
        return subprocess.run([go, "env", "GOROOT"], capture_output=True, text=True, check=True).stdout.strip()


GOROOT = test_goroot()
REC = TSITE.Recorder(lambda rel: GO, goroot=GOROOT)   # one helper build for the whole module


class Sites(unittest.TestCase):
    def site(self, old, new):
        r = REC.site(one_edit(old, new))
        self.assertNotIn("error", r, r)
        self.assertEqual(len(r["sites"]), 1)
        return r["sites"][0]

    def check(self, old, new, func, region, kind, depth, lit=False):
        s = self.site(old, new)
        self.assertEqual((s["enclosing_func"], s["region"], s["loop_kind"], s["loop_depth"], s["func_lit"]),
                         (func, region, kind, depth, lit), s)
        self.assertEqual(s["line"], GO[:GO.index(old)].count("\n") + 1)

    def test_for_body(self):
        self.check("int(b[i]) * 3", "int(b[i]) * 4", "Body", "loop_body", "three_clause", 1)

    def test_for_condition(self):
        self.check("len(b)-7", "len(b)-8", "Cond", "loop_cond", "cond_only", 1)

    def test_for_post_with_method_name(self):
        self.check("i += 5", "i += 6", "T.Post", "loop_post", "three_clause", 1)

    def test_for_init(self):
        self.check("for i := 0; i < len(b); i++ {\n\t\ts += int", "for i := 1; i < len(b); i++ {\n\t\ts += int",
                   "Body", "loop_init", "three_clause", 1)

    def test_range_expr_and_body(self):
        self.check("xs[1:]", "xs[2:]", "Ranged", "range_expr", "range", 1)
        self.check("x + 11", "x + 12", "Ranged", "loop_body", "range", 1)

    def test_bare_for(self):
        self.check("i += 13", "i += 14", "Bare", "loop_body", "bare", 1)

    def test_no_loop(self):
        self.check("len(b) > 17", "len(b) > 18", "NoLoop", "none", "none", 0)

    def test_nested_innermost(self):
        self.check("j * 19", "j * 20", "Nested", "loop_body", "three_clause", 2)

    def test_func_literal_outside_any_loop(self):
        self.check("len(b) + 23", "len(b) + 24", "Lit", "none", "none", 0, lit=True)

    def test_loop_outside_a_func_literal_does_not_count(self):
        self.check("return 29", "return 30", "InLitLoop", "none", "none", 0, lit=True)

    def test_two_hunks_two_sites(self):
        new = GO.replace("int(b[i]) * 3", "int(b[i]) * 4").replace("len(b) > 17", "len(b) > 18")
        r = REC.site(unified("x/synth.go", GO, new))
        self.assertEqual([(s["enclosing_func"], s["region"]) for s in r["sites"]], [("Body", "loop_body"), ("NoLoop", "none")])

    def test_toy_json_edit(self):
        d = json.dumps({"path": "x/synth.go", "old": "len(b)-7", "new": "len(b)-8"})
        r = REC.site(d)
        self.assertEqual(r["sites"][0]["region"], "loop_cond")

    def test_spans_narrow_to_changed_characters(self):
        _, sp = TSITE.spans(one_edit("int(b[i]) * 3", "int(b[i]) * 4"), lambda rel: GO)
        self.assertEqual(len(sp), 1)
        a, b = sp[0]
        self.assertEqual(GO.encode()[a:b], b"3")


class Failures(unittest.TestCase):
    def test_no_toolchain_is_an_error_record(self):
        def boom():
            raise RuntimeError("no pinned go here")
        r = TSITE.Recorder(lambda rel: GO, goroot=boom).site(one_edit("len(b) > 17", "len(b) > 18"))
        self.assertEqual(list(r), ["error"])
        self.assertIn("no pinned go here", r["error"])

    def test_unparsable_source_is_an_error_record(self):
        bad = "package synth\nfunc F( {\n\treturn 1\n}\n"
        r = TSITE.Recorder(lambda rel: bad, goroot=GOROOT).site(unified("x/bad.go", bad, bad.replace("return 1", "return 2")))
        self.assertEqual(list(r), ["error"])
        self.assertIn("parse", r["error"])

    def test_diff_not_matching_the_file_is_an_error_record(self):
        r = REC.site(unified("x/synth.go", "package other\n", "package other2\n"))
        self.assertEqual(list(r), ["error"])

    def test_garbage_diff_is_an_error_record(self):
        self.assertEqual(list(REC.site("not a diff")), ["error"])

    def test_helper_is_gofmt_and_vet_clean(self):
        go = os.path.join(GOROOT, "bin")
        r = subprocess.run([os.path.join(go, "gofmt"), "-l", "."], cwd=TSITE.HELPER_DIR, capture_output=True, text=True, check=True)
        self.assertEqual(r.stdout.strip(), "")
        env = {"PATH": go + ":/usr/bin:/bin", "GOROOT": GOROOT, "GOTOOLCHAIN": "local", "GOPROXY": "off", "GOFLAGS": "",
               "GOCACHE": os.path.join(REC.tmp or tempfile.gettempdir(), "vetcache"), "HOME": tempfile.gettempdir()}
        r = subprocess.run([os.path.join(go, "go"), "vet", "."], cwd=TSITE.HELPER_DIR, capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_helper_build_goes_outside_the_repo(self):
        REC.site(one_edit("len(b) > 17", "len(b) > 18"))
        self.assertIsNotNone(REC.bin)
        self.assertFalse(os.path.abspath(REC.bin).startswith(os.path.abspath(EDV0) + os.sep))


class InTheRun(unittest.TestCase):
    """The flag inside a toy run whose first gap's replays all hang (test_edv0_run's toy setUp and _hang_on, borrowed so that
    the toy's own tests are not run twice)."""
    setUp = TR.EDv0Toy.setUp
    _hang_on = TR.EDv0Toy._hang_on

    def _ledger(self, **kw):
        self.setUp()
        self._hang_on(lambda i: i == 0)
        E.Run(self.ad, self.gate, self.log, cand_cap=40, **kw).run(max_rounds=10, need=99)
        return [LN.norm(r["payload"], self.work) for r in S.read_records(self.log)]

    @staticmethod
    def _strip(recs, keys=("edit_site",)):
        out = []
        for p in recs:
            out.append({k: v for k, v in p.items() if not (k in keys and p.get("stage") in ("replay_timeout", "run_start"))})
        return out

    def _norm(self, recs):
        """dev_gaps/ledger_norm.py's rule (timing keys dropped, the work dir prefix rewritten), as for b6 = b6d."""
        return recs

    def test_flag_off_key_sets(self):
        recs = self._ledger()
        rt = [p for p in recs if p.get("stage") == "replay_timeout"]
        self.assertGreater(len(rt), 0)
        for p in rt:
            self.assertEqual(set(p), {"stage", "gap", "candidate_id", "replay_timeout"})
        self.assertNotIn("edit_site", [p for p in recs if p.get("stage") == "run_start"][0])
        self.assertIs(inspect.signature(E.Run.__init__).parameters["timeout_site"].default, False)

    def test_flag_on_adds_only_the_key(self):
        off = self._ledger()
        orig = TSITE.Recorder.__init__

        def with_test_go(self_, file_text, goroot=None):
            orig(self_, file_text, goroot=GOROOT)
        TSITE.Recorder.__init__ = with_test_go
        try:
            on = self._ledger(timeout_site=True)
        finally:
            TSITE.Recorder.__init__ = orig
        self.assertEqual(self._norm(self._strip(on)), self._norm(off))
        self.assertIs([p for p in on if p.get("stage") == "run_start"][0]["edit_site"], True)
        rt = [p for p in on if p.get("stage") == "replay_timeout"]
        self.assertGreater(len(rt), 0)
        for p in rt:
            self.assertEqual(set(p), {"stage", "gap", "candidate_id", "replay_timeout", "edit_site"})
            self.assertIn("sites", p["edit_site"], p["edit_site"])
            self.assertEqual(p["edit_site"]["sites"][0]["region"], "none")   # the toy detector has no loops

    def test_forced_helper_failure_changes_nothing_but_the_key(self):
        off = self._ledger()
        orig = TSITE.Recorder.__init__

        def broken(self_, file_text, goroot=None):
            orig(self_, file_text, goroot=lambda: (_ for _ in ()).throw(RuntimeError("forced failure")))
        TSITE.Recorder.__init__ = broken
        try:
            on = self._ledger(timeout_site=True)
        finally:
            TSITE.Recorder.__init__ = orig
        self.assertEqual(self._norm(self._strip(on)), self._norm(off))
        rt = [p for p in on if p.get("stage") == "replay_timeout"]
        self.assertTrue(rt)
        for p in rt:
            self.assertEqual(list(p["edit_site"]), ["error"])
            self.assertIn("forced failure", p["edit_site"]["error"])

    def test_tree_id_unchanged_by_the_recorder(self):
        before = self.ad.tree_id()
        TSITE.Recorder(self.ad.file_text, goroot=GOROOT).site(json.dumps({"path": "detect.go", "old": "len(b) >= 2", "new": "len(b) >= 3"}))
        self.assertEqual(self.ad.tree_id(), before)


class NothingReadsTheKey(unittest.TestCase):
    READ = re.compile(r"""(\[\s*["']edit_site["']\s*\]|\.get\(\s*["']edit_site["']|["']edit_site["']\s+in\b)""")

    def test_no_reader_in_run_core_adapter_or_harness(self):
        roots = [os.path.join(EDV0, d) for d in ("run", "core", "adapter")]
        roots.append(os.path.join(os.path.dirname(os.path.dirname(EDV0)), "edv0", "harness"))   # research/edv0/harness
        for r in roots:
            self.assertTrue(os.path.isdir(r), r)
        hits, seen = [], 0
        for root in roots:
            for dp, _, fs in os.walk(root):
                for f in fs:
                    if not f.endswith(".py"):
                        continue
                    seen += 1
                    with open(os.path.join(dp, f), encoding="utf-8") as fh:
                        for n, ln in enumerate(fh, 1):
                            if self.READ.search(ln):
                                hits.append("%s:%d" % (os.path.join(dp, f), n))
        self.assertGreater(seen, 10)
        self.assertEqual(hits, [])

    def test_the_pattern_catches_a_reader(self):
        for ln in ('x = row["edit_site"]', "row.get('edit_site')", 'if "edit_site" in row:'):
            self.assertTrue(self.READ.search(ln), ln)
        self.assertFalse(self.READ.search('**({"edit_site": rec.site(d)} if rec else {})'))

    def test_the_key_survives_ledger_norm(self):
        self.assertFalse(LN.TIMING.search("edit_site"))


if __name__ == "__main__":
    unittest.main()
