#!/usr/bin/env python3
"""Run every test suite and --self-test in research/, as listed in research/ci/suites.json.

Every suite in the tree runs, registered or not (before this tool, 11 of 13 unittest suites and all but three
--self-test scripts were never run). The registry sets a suite's shard, tier (pr or nightly), timeout and root;
a suite it does not name runs with defaults (auto_suites), and --check-registry lists those as notes. A suite is
found by:
  - a directory that holds a tracked test_*.py file (a unittest suite, run with run_tests_strict.py, where a
    skipped test fails the run);
  - a tracked .py file whose source holds the string "--self-test" (run as `python -B FILE --self-test`);
  - a tracked *selftest*.py file, or a test_*.py file that does not use unittest (run as a script with the
    registry's args).
A suite that must not run in CI goes in "not_run" with its reason. Standard library only, Python 3.9 syntax.

Usage (from the repository root):
  run_suites.py --check-registry
  run_suites.py --matrix [--tier pr|nightly]          JSON list of shards with work, for the CI matrix
  run_suites.py --shard NAME [--tier pr|nightly] [--changed-from REV] [--summary FILE]
                                                      (--changed-from: a pull request runs only the suites its
                                                      change touches, by research/ci/affected.py)
  run_suites.py --only ID [ID ...]
  run_suites.py --self-test
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
REGISTRY = HERE / "suites.json"
KINDS = ("unittest", "selftest", "script")
TIERS = ("pr", "nightly")
TIMEOUT = 1800


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def validate(reg, root):
    """Problems with the registry itself: ids, kinds, shards, tiers and paths."""
    problems = []
    shards = reg.get("shards") or []
    seen = set()
    for s in reg.get("suites", []):
        sid = s.get("id")
        if not sid or sid in seen:
            problems.append("suite id missing or repeated: %r" % sid)
        seen.add(sid)
        if s.get("kind") not in KINDS:
            problems.append("%s: kind must be one of %s" % (sid, ", ".join(KINDS)))
            continue
        if s.get("shard") not in shards:
            problems.append("%s: shard %r is not in shards" % (sid, s.get("shard")))
        if "python" in s and not (isinstance(s["python"], str) and os.path.isabs(s["python"])):
            problems.append("%s: python must be an absolute path" % sid)
        if "known_issue" in s and not (isinstance(s["known_issue"], str) and s["known_issue"].strip()):
            problems.append("%s: known_issue must be a non-empty reason (it never turns a failure into a pass)" % sid)
        if not isinstance(s.get("root", False), bool):
            problems.append("%s: root must be true or false" % sid)
        if s.get("tier", "pr") not in TIERS:
            problems.append("%s: tier must be one of %s" % (sid, ", ".join(TIERS)))
        if s["kind"] == "unittest":
            d = root / s.get("cwd", "") / s.get("start", ".")
            if not d.is_dir():
                problems.append("%s: no directory %s" % (sid, d.relative_to(root)))
        else:
            p = root / s.get("path", "")
            if not s.get("path") or not p.is_file():
                problems.append("%s: no file %s" % (sid, s.get("path")))
            elif s["kind"] == "selftest" and "--self-test" not in p.read_text(encoding="utf-8", errors="replace"):
                problems.append("%s: %s has no --self-test" % (sid, s["path"]))
    if reg.get("auto_shard", "fast") not in shards:
        problems.append("auto_shard %r is not in shards" % reg.get("auto_shard", "fast"))
    for key, reason in (reg.get("not_run") or {}).items():
        if not str(reason).strip():
            problems.append("not_run %s: give a reason" % key)
        if not (root / key).exists():
            problems.append("not_run %s: no such path" % key)
    return problems


def tracked_py(root):
    """Tracked .py files under research/ (git ls-files; every .py file when the tree is not a git checkout)."""
    try:
        out = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--", "research"], check=True,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.decode()
        files = [f for f in out.split("\0") if f.endswith(".py")]
        if not files:
            raise OSError("not a git checkout")
    except (OSError, subprocess.CalledProcessError):
        files = [str(p.relative_to(root)) for p in (root / "research").rglob("*.py")]
    return sorted(f for f in files if "/__pycache__/" not in f)


def discover(root):
    """(unittest dirs, self-test files, selftest scripts) found in the tree, as repository-relative paths."""
    dirs, selftests, scripts = set(), set(), set()
    for f in tracked_py(root):
        name = os.path.basename(f)
        try:
            text = (root / f).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if name.startswith("test_"):
            if re.search(r"\bunittest\b|\bpytest\b|TestCase", text):
                dirs.add(os.path.dirname(f))
            else:   # a plain script named test_*.py (run as `python -B FILE`)
                scripts.add(f)
            continue
        if "selftest" in name.lower() or "self_test" in name.lower():
            scripts.add(f)
            continue
        if "--self-test" in text:
            selftests.add(f)
    return dirs, selftests, scripts


def registry_gaps(reg, root):
    """Suites in the tree that the registry neither runs nor excludes."""
    covered_dirs = set()
    covered_files = set()
    for s in reg.get("suites", []):
        if s.get("kind") == "unittest":
            covered_dirs.add(os.path.normpath(os.path.join(s.get("cwd", ""), s.get("start", "."))))
        elif s.get("path"):
            covered_files.add(os.path.normpath(s["path"]))
    excluded = {os.path.normpath(k) for k in (reg.get("not_run") or {})}
    dirs, selftests, scripts = discover(root)
    gaps = []
    for d in sorted(dirs):
        if os.path.normpath(d) not in covered_dirs | excluded:
            gaps.append("unittest suite not in suites.json: %s" % d)
    for f in sorted(selftests | scripts):
        if os.path.normpath(f) not in covered_files | excluded:
            gaps.append("self-test not in suites.json: %s" % f)
    return gaps


def auto_suites(reg, root):
    """Entries for the suites the registry does not name, so a new suite runs in CI without a registry edit:
    a unittest directory and a --self-test script run in the 'auto_shard' (default fast) on every change, a
    *selftest*.py script (often long) in the nightly tier. Each has a 15-minute timeout. Register a suite to give
    it a shard, a tier, root or a longer timeout; list it in not_run to keep it out."""
    shard = reg.get("auto_shard", "fast")
    out = []
    for gap in registry_gaps(reg, root):
        kind, path = gap.split(": ", 1)
        entry = {"id": "auto:" + path, "shard": shard, "timeout": 900, "auto": True}
        if kind.startswith("unittest"):
            if os.path.basename(path) == "tests":
                entry.update(kind="unittest", cwd=os.path.dirname(path), start="tests")
            else:
                entry.update(kind="unittest", cwd=path, start=".")
        elif "selftest" in os.path.basename(path).lower() or "self_test" in os.path.basename(path).lower():
            entry.update(kind="script", path=path, args=[], tier="nightly")
        elif os.path.basename(path).startswith("test_"):
            entry.update(kind="script", path=path, args=[])
        else:
            entry.update(kind="selftest", path=path)
        out.append(entry)
    return out


def workflow_shards(path):
    """The shard list of the CI matrix (`shard: [a, b]` in ci.yml), or None when it is not found."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError:
        return None
    m = re.search(r"^\s*shard:\s*\[([^\]]*)\]", text, re.M)
    return [x.strip().strip("'\"") for x in m.group(1).split(",") if x.strip()] if m else None


def selected(reg, tier, shard=None, only=None):
    tiers = ("pr",) if tier == "pr" else TIERS
    out = []
    for s in reg["suites"]:
        if only is not None:
            if s["id"] in only:
                out.append(s)
            continue
        if s.get("tier", "pr") in tiers and (shard is None or s["shard"] == shard):
            out.append(s)
    return out


def command(s, root):
    # A given interpreter is resolved through symlinks (/usr/bin/python3 -> /etc/alternatives/... would point out of
    # a jail that mounts only system directories).
    py = [os.path.realpath(s["python"]) if s.get("python") else sys.executable, "-B"]
    if s.get("root") and os.geteuid() != 0:
        # sudo resets PATH and HOME: keep the job's PATH (Go, Python) and the environment.
        py = ["sudo", "-E", "env", "PATH=" + os.environ.get("PATH", "")] + py
    if s["kind"] == "unittest":
        return py + [str(HERE / "run_tests_strict.py"), "--cwd", str(root / s["cwd"]), "--start", s.get("start", ".")] + \
            sum((["--allow-skip", t] for t in s.get("allow_skip", [])), []), str(root)
    path = root / s["path"]
    args = ["--self-test"] if s["kind"] == "selftest" else list(s.get("args", []))
    return py + [path.name] + args, str(path.parent)


def run(suites, root, summary=None, gh=False, quiet=False):
    rows, failed = [], []
    for s in suites:
        argv, cwd = command(s, root)
        if gh:
            print("::group::%s" % s["id"], flush=True)
        print("$ (cd %s && %s)" % (os.path.relpath(cwd, root), " ".join(argv)), flush=True)
        t0 = time.time()
        try:
            rc = subprocess.run(argv, cwd=cwd, timeout=s.get("timeout", TIMEOUT),
                                stdout=subprocess.DEVNULL if quiet else None, stderr=subprocess.DEVNULL if quiet else None).returncode
        except subprocess.TimeoutExpired:
            rc = "timeout"
        dt = time.time() - t0
        if gh:
            print("::endgroup::", flush=True)
        ok = rc == 0
        print("%s %s (%.0fs)" % ("PASS" if ok else "FAIL rc=%s" % rc, s["id"], dt), flush=True)
        if not ok:
            failed.append(s["id"])
            if gh:
                print("::error title=suite failed::%s (%s) exited %s" % (s["id"], s.get("path") or s.get("cwd"), rc))
            if s.get("known_issue"):
                print("known issue (still a failure): %s: %s" % (s["id"], s["known_issue"]), flush=True)
        rows.append((s["id"], s["kind"], "pass" if ok else "**FAIL**", "%.0f" % dt))
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write("| suite | kind | result | seconds |\n|---|---|---|---|\n")
            for r in rows:
                f.write("| %s | %s | %s | %s |\n" % r)
            f.write("\n%d suites, %d failed\n\n" % (len(rows), len(failed)))
    print("suites: %d run, %d failed%s" % (len(rows), len(failed), (": " + ", ".join(failed)) if failed else ""))
    return 1 if failed or not rows else 0


def self_test():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "research/a/tests").mkdir(parents=True)
        (root / "research/a/tests/test_x.py").write_text("import unittest\nclass T(unittest.TestCase):\n"
                                                         "    def test_ok(self):\n        pass\n")
        (root / "research/b").mkdir(parents=True)
        (root / "research/b/tool.py").write_text("import sys\nassert sys.argv[1:] == ['--self-test']\nprint('ok')\n")
        (root / "research/b/my_selftest.py").write_text("print('ok')\n")
        (root / "research/b/plain.py").write_text("print('no tests here')\n")
        (root / "research/c").mkdir(parents=True)
        (root / "research/c/test_script.py").write_text("print('a plain test script')\n")
        reg = {"shards": ["s"], "suites": [
            {"id": "a", "kind": "unittest", "cwd": "research/a", "start": "tests", "shard": "s"},
            {"id": "b", "kind": "selftest", "path": "research/b/tool.py", "shard": "s"},
            {"id": "c", "kind": "script", "path": "research/b/my_selftest.py", "args": [], "shard": "s", "tier": "nightly"},
            {"id": "d", "kind": "script", "path": "research/c/test_script.py", "args": [], "shard": "s"}],
            "not_run": {}, "auto_shard": "s"}
        assert validate(reg, root) == [], validate(reg, root)
        assert registry_gaps(reg, root) == [], registry_gaps(reg, root)
        # A suite left out of the registry is reported, of each of the three kinds.
        for drop, want in (("a", "unittest suite not in suites.json: research/a/tests"),
                           ("b", "self-test not in suites.json: research/b/tool.py"),
                           ("c", "self-test not in suites.json: research/b/my_selftest.py")):
            r = dict(reg, suites=[s for s in reg["suites"] if s["id"] != drop])
            assert registry_gaps(r, root) == [want], (drop, registry_gaps(r, root))
        # ... unless excluded with a reason; an empty reason or a missing path is refused.
        r = dict(reg, suites=reg["suites"][1:], not_run={"research/a/tests": "needs hardware"})
        assert registry_gaps(r, root) == [] and validate(r, root) == []
        assert validate(dict(r, not_run={"research/a/tests": " "}), root)
        assert validate(dict(r, not_run={"research/zz": "gone"}), root)
        bad = [dict(x, known_issue=" ") if i == 0 else x for i, x in enumerate(reg["suites"])]
        assert any("known_issue" in p for p in validate(dict(reg, suites=bad), root))
        ok_ki = [dict(x, known_issue="tracked") if i == 0 else x for i, x in enumerate(reg["suites"])]
        assert validate(dict(reg, suites=ok_ki), root) == []
        # Suites left out of the registry still run, from auto_suites: a unittest directory and a --self-test on
        # every change, a *selftest* script nightly.
        auto = auto_suites(dict(reg, suites=[]), root)
        by_id = {e["id"]: e for e in auto}
        assert by_id["auto:research/a/tests"]["cwd"] == "research/a" and by_id["auto:research/a/tests"]["start"] == "tests"
        assert by_id["auto:research/b/tool.py"]["kind"] == "selftest" and by_id["auto:research/b/tool.py"].get("tier", "pr") == "pr"
        assert by_id["auto:research/b/my_selftest.py"]["tier"] == "nightly"
        assert by_id["auto:research/c/test_script.py"]["kind"] == "script" and "tier" not in by_id["auto:research/c/test_script.py"]
        assert validate(dict(reg, suites=auto), root) == [], validate(dict(reg, suites=auto), root)
        devnull = open(os.devnull, "w")
        old, sys.stdout = sys.stdout, devnull
        try:
            assert run(selected(dict(reg, suites=auto), "nightly"), root, quiet=True) == 0
        finally:
            sys.stdout = old
            devnull.close()
        assert auto_suites(reg, root) == []
        r = {k: v for k, v in reg.items() if k != "auto_shard"}
        assert {e["shard"] for e in auto_suites(dict(r, suites=[]), root)} == {"fast"}   # the default
        assert validate(r, root) == ["auto_shard 'fast' is not in shards"]
        # Registry errors: repeated id, unknown shard, kind or tier, missing path, selftest without --self-test.
        bad = [dict(reg["suites"][0]), dict(reg["suites"][0], id="g", shard="nope"), dict(reg["suites"][1], id="h", kind="x"),
               dict(reg["suites"][1], id="dd", tier="weekly"), dict(reg["suites"][1], id="e", path="research/b/none.py"),
               dict(reg["suites"][1], id="f", path="research/b/plain.py")]
        assert len(validate(dict(reg, suites=reg["suites"] + bad), root)) == 6, validate(dict(reg, suites=reg["suites"] + bad), root)
        wf = root / "ci.yml"
        wf.write_text("    matrix:\n        shard: [s, 'b2']\n")
        assert workflow_shards(wf) == ["s", "b2"] and workflow_shards(root / "none.yml") is None
        # root: true runs through sudo only when not already root.
        argv, _ = command(dict(reg["suites"][1], root=True), root)
        assert (argv[0] == "sudo") == (os.geteuid() != 0), argv
        assert validate(dict(reg, suites=[dict(reg["suites"][1], root="yes")]), root)
        # python: an interpreter other than the one running this tool (an absolute path).
        assert command(dict(reg["suites"][1], python=sys.executable), root)[0][0] == os.path.realpath(sys.executable)
        assert validate(dict(reg, suites=[dict(reg["suites"][1], python="python3")]), root)
        # Tiers: pr runs pr only, nightly runs both.
        assert [s["id"] for s in selected(reg, "pr")] == ["a", "b", "d"]
        assert [s["id"] for s in selected(reg, "nightly")] == ["a", "b", "c", "d"]
        # Running: all pass; a failing suite fails the run; an empty selection fails.
        devnull = open(os.devnull, "w")
        old, sys.stdout = sys.stdout, devnull
        try:
            assert run(selected(reg, "nightly"), root, quiet=True) == 0
            (root / "research/b/tool.py").write_text("raise SystemExit(3)\n")
            assert run(selected(reg, "nightly"), root, quiet=True) == 1
            assert run([], root) == 1
        finally:
            sys.stdout = old
            devnull.close()
    print("run_suites self-test: ok")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--check-registry", action="store_true")
    ap.add_argument("--matrix", action="store_true")
    ap.add_argument("--shard")
    ap.add_argument("--only", nargs="+")
    ap.add_argument("--tier", choices=TIERS, default="pr")
    ap.add_argument("--summary")
    ap.add_argument("--changed-from", default="",
                    help="run only the suites a change since REV touches (research/ci/affected.py); empty: all")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    reg = load(REGISTRY)
    problems = validate(reg, ROOT)
    if a.check_registry:
        for g in registry_gaps(reg, ROOT):
            print("registry note (runs automatically, register it to set its shard or tier): " + g)
        wf = workflow_shards(ROOT / ".github" / "workflows" / "ci.yml")
        if wf != reg["shards"]:
            problems.append("ci.yml matrix shards %s differ from suites.json shards %s" % (wf, reg["shards"]))
        for p in problems:
            print("registry: " + p)
        n = len(reg["suites"])
        print("suite registry: %s (%d suites, %d excluded)" % ("ok" if not problems else "%d problems" % len(problems), n,
                                                               len(reg.get("not_run") or {})))
        if a.summary:
            with open(a.summary, "a", encoding="utf-8") as f:
                f.write("Suite registry: %d suites, %d problems\n\n" % (n, len(problems)))
        return 1 if problems else 0
    if problems:
        for p in problems:
            print("registry: " + p)
        return 1
    reg = dict(reg, suites=reg["suites"] + auto_suites(reg, ROOT))
    if a.matrix:
        shards = [sh for sh in reg["shards"] if selected(reg, a.tier, shard=sh)]
        print(json.dumps(shards))
        return 0
    if a.shard is None and a.only is None:
        ap.error("give --shard, --only, --matrix, --check-registry or --self-test")
    suites = selected(reg, a.tier, shard=a.shard, only=set(a.only) if a.only else None)
    if a.only and len(suites) != len(set(a.only)):
        print("unknown suite id in --only")
        return 2
    if a.changed_from:
        import affected
        py, rd = affected.scan_files(ROOT), (lambda f: (ROOT / f).read_text("utf-8", "replace"))
        deps, srcs = affected.dependencies(reg["suites"], py, rd), affected.sources(reg["suites"], py, rd)
        full, why, ids = affected.select(reg["suites"], affected.changed_files(ROOT, a.changed_from), deps, srcs)
        if not full:
            suites = [s for s in suites if s["id"] in set(ids)]
        note = "suite selection since %s: %s; %s" % (a.changed_from, "full" if full else "affected only", why)
        print(note, flush=True)
        if a.summary:
            with open(a.summary, "a", encoding="utf-8") as f:
                f.write(note + "\n\n")
        if not suites:
            print("suites: 0 run (this change touches no suite of this shard)")
            return 0
    return run(suites, ROOT, a.summary, gh=bool(os.environ.get("GITHUB_ACTIONS")))


if __name__ == "__main__":
    sys.exit(main())
