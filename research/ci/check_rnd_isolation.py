#!/usr/bin/env python3
"""MF10: keep research/rnd/ (free R&D) apart from the protected, decisive code (E-CUM validity).

Three rules, each a CI failure:
  (a) A change (pull request, or push to main) that touches any file under research/rnd/ touches no protected
      file. Protected: research/engineering/{m1_pipeline, m2_pipeline, m2_a1, a2_m1, m2_a2, decisive_template,
      decisive_analysis, arm_harness, m3_generator}/**, research/contracts/**, research/falsification/**, and every
      pre-registration .md with its .sha256 sidecar (a basename holding PREREG, outside research/rnd/).
  (b) No file under research/rnd/ is inside any arm's program_include in the decisive config template: no arm's
      program_dir is or contains research/rnd/, no include pattern leaves program_dir or names rnd/, and no
      tracked file matched by an include sits under research/rnd/.
  (c) pin_config.py --hashes on the template gives exactly the committed tree hashes
      (research/ci/decisive_tree_hashes.json). A deliberate change to an arm's code updates that file in the same
      reviewed change, so a silent change to the decisive program fails here.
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
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
RND = "research/rnd/"
TEMPLATE = "research/engineering/decisive_template/decisive_config.template.json"
PIN_CONFIG = "research/engineering/decisive_template/pin_config.py"
HASHES = HERE / "decisive_tree_hashes.json"
PROTECTED_DIRS = tuple("research/engineering/%s/" % d for d in (
    "m1_pipeline", "m2_pipeline", "m2_a1", "a2_m1", "m2_a2", "decisive_template", "decisive_analysis",
    "arm_harness", "m3_generator")) + ("research/contracts/", "research/falsification/")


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


def rule_b(template, tracked):
    """Problems of rule (b) for a decisive config template (dict) and the tracked repository paths."""
    problems = []
    rnd = RND.rstrip("/")
    for arm in template.get("arms", []):
        name = arm.get("name", "?")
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
    return problems


def parse_hashes(text):
    out = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 2:
            out[parts[0]] = parts[1]
    return out


def rule_c(expected, actual):
    """Problems of rule (c): the committed tree hashes against pin_config.py --hashes."""
    problems = []
    for arm in sorted(set(expected) | set(actual)):
        e, a = expected.get(arm), actual.get(arm)
        if e != a:
            problems.append("(c) %s: tree hash %s, committed %s" % (arm, a or "missing", e or "missing"))
    if not actual:
        problems.append("(c) pin_config.py --hashes printed no hash")
    return problems


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT)] + list(args), check=True, stdout=subprocess.PIPE).stdout.decode()


def changed_files(base, head):
    return [p for p in git("diff", "--name-only", "--no-renames", "%s...%s" % (base, head)).splitlines() if p]


def pin_hashes():
    out = subprocess.run([sys.executable, "-B", str(ROOT / PIN_CONFIG), "--template", str(ROOT / TEMPLATE),
                          "--repo", str(ROOT), "--hashes"], check=True, stdout=subprocess.PIPE, cwd=str(ROOT))
    return parse_hashes(out.stdout.decode())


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
    # (b) the real layout passes; an include escaping into rnd, an rnd program_dir or a glob over rnd fail.
    good = {"arms": [{"name": "A0", "program_dir": "research/engineering", "program_include": ["m1_pipeline/*.py"]}]}
    tracked = ["research/engineering/m1_pipeline/m1.py", "research/rnd/m1.py"]
    assert rule_b(good, tracked) == []
    esc = {"arms": [{"name": "A0", "program_dir": "research/engineering", "program_include": ["../rnd/*.py"]}]}
    assert rule_b(esc, tracked), "escape"
    rd = {"arms": [{"name": "A0", "program_dir": "research/rnd", "program_include": ["*.py"]}]}
    assert rule_b(rd, tracked), "rnd program_dir"
    wide = {"arms": [{"name": "A0", "program_dir": "research", "program_include": ["*/m1.py"]}]}
    assert any("matches research/rnd/m1.py" in p for p in rule_b(wide, tracked)), rule_b(wide, tracked)
    # (c) equal hashes pass; a changed, missing or extra arm fails; no output fails.
    exp = {"A0": "059b", "A1": "3ae2"}
    assert rule_c(exp, dict(exp)) == []
    assert len(rule_c(exp, {"A0": "0000", "A1": "3ae2"})) == 1
    assert len(rule_c(exp, {"A0": "059b"})) == 1
    assert len(rule_c(exp, dict(exp, A9="ffff"))) == 1
    assert rule_c(exp, {})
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
    with open(ROOT / TEMPLATE, encoding="utf-8") as f:
        template = json.load(f)
    with open(HASHES, encoding="utf-8") as f:
        expected = json.load(f)["tree_sha256"]
    problems = rule_a(changed) + rule_b(template, tracked) + rule_c(expected, pin_hashes())
    for p in problems:
        print("MF10 " + p)
    verdict = "ok" if not problems else "%d problems" % len(problems)
    print("rnd isolation (MF10): %s (%d changed files since %s, %d arms)" % (verdict, len(changed), a.base,
                                                                           len(template.get("arms", []))))
    if a.summary:
        with open(a.summary, "a", encoding="utf-8") as f:
            f.write("rnd isolation (MF10): %s\n\n" % verdict)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
