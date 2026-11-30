#!/usr/bin/env python3
"""MF10: keep research/rnd/ (free R&D) apart from the protected, decisive code (E-CUM validity).

Three rules, each a CI failure:
  (a) A change (pull request, or push to main) that touches any file under research/rnd/ touches no protected
      file. Protected: research/engineering/{m1_pipeline, m2_pipeline, m2_a1, a2_m1, m2_a2, decisive_template,
      decisive_analysis, arm_harness, m3_generator}/**, research/contracts/**, research/falsification/**,
      research/experiments/**, research/ci/**, .github/**, and every pre-registration .md with its .sha256 sidecar (a
      basename holding PREREG, outside research/rnd/).
  (b) No file under research/rnd/ can enter a program. A program is any object with program_dir and
      program_include in a tracked JSON file outside research/rnd/ (the decisive template, the run configs, the
      SYSTEM.json files): no program_dir is or contains research/rnd/, no include pattern leaves program_dir or
      names rnd/, no tracked file matched by an include sits under research/rnd/, and no string anywhere in such a
      file (visible_roots, tools_ro, system_ro, argv, forbid, ...) names research/rnd/ or an rnd/ path segment.
  (c) Every program's tree hash (harness_v2.copy_program, then arm_harness.tree_sha) equals the committed one in
      research/ci/decisive_tree_hashes.json, which lists every program file: a new or removed one fails until it is
      listed. A declared 64-hex program_sha256 must equal it too, and pin_config.py --hashes on the decisive
      template must agree. A deliberate change to an arm's code updates that file in the same reviewed change, so
      a silent change to a decisive program fails here.
Standard library only, Python 3.9 syntax.
Usage (from the repository root):
  check_rnd_isolation.py [--base REV] [--head REV] [--summary FILE]   (--base defaults to HEAD^1: on a push to
                                                                         main, the merged change)
  check_rnd_isolation.py --self-test
"""
import argparse
import fnmatch
import json
import os
import posixpath
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
RND = "research/rnd/"
TEMPLATE = "research/engineering/decisive_template/decisive_config.template.json"
PIN_CONFIG = "research/engineering/decisive_template/pin_config.py"
HASHES = HERE / "decisive_tree_hashes.json"
PROTECTED_DIRS = tuple("research/engineering/%s/" % d for d in (
    "m1_pipeline", "m2_pipeline", "m2_a1", "a2_m1", "m2_a2", "decisive_template", "decisive_analysis",
    "arm_harness", "m3_generator")) + ("research/contracts/", "research/falsification/",
                                                  "research/experiments/", "research/ci/", ".github/")
RND_STRING = re.compile(r"(^|[^A-Za-z0-9_.-])(research/)?rnd(/|$)")
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def is_rnd(path):
    return path.startswith(RND)


def is_protected(path):
    if is_rnd(path):
        return False
    if path.startswith(PROTECTED_DIRS):
        return True
    base = posixpath.basename(path)
    return "PREREG" in base.upper() and base.endswith((".md", ".sha256"))


def rule_a(changed):
    """Problems of rule (a) for a list of changed repository paths."""
    rnd = sorted(p for p in changed if is_rnd(p))
    prot = sorted(p for p in changed if is_protected(p))
    if rnd and prot:
        return ["(a) research/rnd/ and protected files change together: rnd %s; protected %s"
                % (", ".join(rnd[:5]) + (" ..." if len(rnd) > 5 else ""),
                   ", ".join(prot[:10]) + (" ..." if len(prot) > 10 else ""))]
    return []


def programs(doc, where=""):
    """(pointer, label, object) for every object holding program_dir and program_include, in document order."""
    if isinstance(doc, dict):
        if "program_dir" in doc and "program_include" in doc:
            yield where or "/", doc.get("name") or doc.get("system_id") or where or "/", doc
        for k, v in doc.items():
            yield from programs(v, "%s/%s" % (where, k))
    elif isinstance(doc, list):
        for i, v in enumerate(doc):
            yield from programs(v, "%s/%d" % (where, i))


def strings(doc):
    if isinstance(doc, dict):
        for k, v in doc.items():
            yield k
            yield from strings(v)
    elif isinstance(doc, list):
        for v in doc:
            yield from strings(v)
    elif isinstance(doc, str):
        yield doc


def rule_b(path, doc, tracked):
    """Problems of rule (b) for one program file (its parsed JSON) and the tracked repository paths."""
    problems = []
    rnd = RND.rstrip("/")
    for ptr, name, arm in programs(doc):
        name = "%s %s" % (path, name)
        pdir = posixpath.normpath(arm.get("program_dir", ""))
        if pdir == rnd or pdir.startswith(RND):
            problems.append("(b) %s: program_dir %s is inside research/rnd/" % (name, pdir))
        for pat in arm.get("program_include", []):
            full = posixpath.normpath(posixpath.join(pdir, pat))
            if pat.startswith("/") or ".." in pat.split("/") or not full.startswith(pdir.rstrip("/") + "/"):
                problems.append("(b) %s: include %r leaves program_dir %s" % (name, pat, pdir))
            if full == rnd or full.startswith(RND):
                problems.append("(b) %s: include %r names research/rnd/" % (name, pat))
            for f in tracked:
                if is_rnd(f) and fnmatch.fnmatchcase(f, full):
                    problems.append("(b) %s: include %r matches %s" % (name, pat, f))
    for x in strings(doc):
        if RND_STRING.search(x):
            problems.append("(b) %s: a field names research/rnd/: %r" % (path, x[:120]))
    return problems


def parse_hashes(text):
    out = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 2:
            out[parts[0]] = parts[1]
    return out


def rule_c(expected, actual, declared=None):
    """Problems of rule (c). expected and actual: {file: {label: tree hash}} (committed, computed); declared:
    {file: {label: program_sha256 written in the file}} (only 64-hex values are compared)."""
    problems = []
    for f in sorted(set(expected) | set(actual)):
        if f not in actual:
            problems.append("(c) %s: listed in decisive_tree_hashes.json but holds no program (or is gone)" % f)
            continue
        if f not in expected:
            problems.append("(c) %s: a program file not listed in decisive_tree_hashes.json" % f)
            continue
        e, a = expected[f], actual[f]
        for arm in sorted(set(e) | set(a)):
            if e.get(arm) != a.get(arm):
                problems.append("(c) %s %s: tree hash %s, committed %s" % (f, arm, a.get(arm) or "missing",
                                                                          e.get(arm) or "missing"))
    for f, arms in sorted((declared or {}).items()):
        for arm, d in sorted(arms.items()):
            if HEX64.match(str(d)) and actual.get(f, {}).get(arm) != d:
                problems.append("(c) %s %s: declared program_sha256 %s, tree hash %s"
                                % (f, arm, d, actual.get(f, {}).get(arm)))
    if not actual:
        problems.append("(c) no program file found")
    return problems


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT)] + list(args), check=True, stdout=subprocess.PIPE).stdout.decode()


def changed_files(base, head):
    return [p for p in git("diff", "--name-only", "--no-renames", "%s...%s" % (base, head)).splitlines() if p]


def pin_hashes():
    out = subprocess.run([sys.executable, "-B", str(ROOT / PIN_CONFIG), "--template", str(ROOT / TEMPLATE),
                          "--repo", str(ROOT), "--hashes"], check=True, stdout=subprocess.PIPE, cwd=str(ROOT))
    return parse_hashes(out.stdout.decode())


def program_files(tracked):
    """{path: parsed JSON} of every tracked JSON file outside research/rnd/ that holds a program."""
    out = {}
    for f in tracked:
        if not f.endswith(".json") or is_rnd(f) or '"program_include"' not in (ROOT / f).read_text("utf-8", "replace"):
            continue
        try:
            doc = json.loads((ROOT / f).read_text("utf-8"))
        except ValueError:
            continue
        if any(True for _ in programs(doc)):
            out[f] = doc
    return out


def tree_hashes(docs):
    """{file: {label: tree hash}} with the harness's own copy and hash (what pin_config.py and the runs use)."""
    sys.path.insert(0, str(ROOT / "research/engineering/arm_harness"))
    import harness_v2  # noqa: E402  (read only)
    from arm_harness import tree_sha  # noqa: E402
    out = {}
    for f, doc in docs.items():
        for _ptr, label, arm in programs(doc):
            with tempfile.TemporaryDirectory() as t:
                dst = os.path.join(t, "p")
                harness_v2.copy_program(str(ROOT / arm["program_dir"]), dst, arm["program_include"])
                out.setdefault(f, {})[label] = tree_sha(dst)
    return out


def self_test():
    # (a) passes for rnd alone or protected alone, fails for both, and for a prereg sidecar with rnd.
    assert rule_a(["research/rnd/x.py", "research/theory/notes.md"]) == []
    assert rule_a(["research/engineering/m1_pipeline/m1.py", "research/ci/run_suites.py"]) == []
    assert rule_a(["research/rnd/PREREG_MINE.md"]) == []   # an rnd prereg is rnd, not protected
    assert len(rule_a(["research/rnd/x.py", "research/engineering/m2_a2/a2.py"])) == 1
    assert len(rule_a(["research/rnd/x.py", "research/theory/E_AUTH1_PREREG.sha256"])) == 1
    for p in ("research/contracts/a/b.json", "research/falsification/gko/x.go", "research/engineering/arm_harness/h.py",
              "research/experiments/m1_synth/PREREG_M1_SYNTH.md"):
        assert is_protected(p), p
    for p in ("research/engineering/relation_learner/x.py", "research/theory/foundations/a.py", "research/rnd/a.py"):
        assert not is_protected(p), p
    for p in (".github/workflows/ci.yml", "research/ci/check_rnd_isolation.py", "research/experiments/e/run.py"):
        assert is_protected(p) and len(rule_a(["research/rnd/x.py", p])) == 1, p   # F1, F2
    # (b) the real layout passes; an include escaping into rnd, an rnd program_dir, a glob over rnd, a nested
    # program and an rnd string in any field fail.
    good = {"arms": [{"name": "A0", "program_dir": "research/engineering", "program_include": ["m1_pipeline/*.py"],
                      "system_ro": ["/usr"], "argv": ["python3", "{program}/m1.py"]}]}
    tracked = ["research/engineering/m1_pipeline/m1.py", "research/rnd/m1.py"]
    assert rule_b("t.json", good, tracked) == []
    esc = {"arms": [{"name": "A0", "program_dir": "research/engineering", "program_include": ["../rnd/*.py"]}]}
    assert rule_b("t.json", esc, tracked), "escape"
    rd = {"arms": [{"name": "A0", "program_dir": "research/rnd", "program_include": ["*.py"]}]}
    assert rule_b("t.json", rd, tracked), "rnd program_dir"
    wide = {"arms": [{"name": "A0", "program_dir": "research", "program_include": ["*/m1.py"]}]}
    assert any("matches research/rnd/m1.py" in p for p in rule_b("t.json", wide, tracked)), rule_b("t.json", wide, tracked)
    nested = {"systems": {"A9": {"program_dir": "research/rnd/acq1", "program_include": ["*.py"]}}}
    assert [x[0] for x in programs(nested)] == ["/systems/A9"] and rule_b("e.json", nested, tracked)
    for field, val in (("visible_roots", ["research/rnd/acq1"]), ("tools_ro", ["/repo/research/rnd"]),
                       ("system_ro", ["/usr", "rnd/kprior"]), ("argv", ["python3", "research/rnd/x.py"]),
                       ("forbid", {"paths": ["x"], "extra": "see rnd/"})):
        bad = {"arms": [dict(good["arms"][0], **{field: val})]}
        assert any("names research/rnd/" in p for p in rule_b("t.json", bad, tracked)), field
    for ok in ("research/engineering/brand/x.py", "grand/total", "rnd_seed", "errnd/"):
        assert not RND_STRING.search(ok), ok
    # (c) equal hashes pass; a changed, missing or extra arm, an unlisted or a vanished file, a wrong declared
    # program_sha256 and no programs at all fail.
    exp = {"t.json": {"A0": "059b", "A1": "3ae2"}}
    assert rule_c(exp, json.loads(json.dumps(exp))) == []
    assert len(rule_c(exp, {"t.json": {"A0": "0000", "A1": "3ae2"}})) == 1
    assert len(rule_c(exp, {"t.json": {"A0": "059b"}})) == 1
    assert len(rule_c(exp, {"t.json": {"A0": "059b", "A1": "3ae2", "A9": "ffff"}})) == 1
    assert len(rule_c(exp, dict(exp, **{"new.json": {"X": "aa"}}))) == 1
    assert len(rule_c(dict(exp, **{"gone.json": {"X": "aa"}}), exp)) == 1
    h = "a" * 64
    assert rule_c({"s.json": {"S": h}}, {"s.json": {"S": h}}, {"s.json": {"S": h}}) == []
    assert rule_c({"s.json": {"S": h}}, {"s.json": {"S": h}}, {"s.json": {"S": "PIN_TREE"}}) == []
    assert len(rule_c({"s.json": {"S": h}}, {"s.json": {"S": h}}, {"s.json": {"S": "b" * 64}})) == 1
    assert rule_c({}, {})
    assert parse_hashes("A0 059b\nA2-P b555\n\n") == {"A0": "059b", "A2-P": "b555"}
    print("check_rnd_isolation self-test: ok")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--base", default=os.environ.get("RND_BASE") or "HEAD^1")
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--summary")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    changed = changed_files(a.base, a.head)
    tracked = [p for p in git("ls-files", "-z").split("\0") if p]
    docs = program_files(tracked)
    with open(HASHES, encoding="utf-8") as f:
        expected = json.load(f)["programs"]
    actual = tree_hashes(docs)
    declared = {f: {label: arm.get("program_sha256") for _p, label, arm in programs(d)} for f, d in docs.items()}
    problems = rule_a(changed)
    for f in sorted(docs):
        problems += rule_b(f, docs[f], tracked)
    problems += rule_c(expected, actual, declared)
    tmpl = actual.get(TEMPLATE, {})
    pinned = pin_hashes()
    if pinned != tmpl:
        problems.append("(c) pin_config.py --hashes %s disagrees with the harness hashes %s" % (pinned, tmpl))
    for p in problems:
        print("MF10 " + p)
    verdict = "ok" if not problems else "%d problems" % len(problems)
    n = sum(len(v) for v in actual.values())
    print("rnd isolation (MF10): %s (%d changed files since %s, %d programs in %d files)"
          % (verdict, len(changed), a.base, n, len(docs)))
    if a.summary:
        with open(a.summary, "a", encoding="utf-8") as f:
            f.write("rnd isolation (MF10): %s\n\n" % verdict)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
