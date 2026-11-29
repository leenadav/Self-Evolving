#!/usr/bin/env python3
"""Check FREEZE_M1_SYNTH.md: recompute the sha256 of every repository-file slot, list PENDING slots, and refuse anything that is not a hash for sealed items.
  python3 -I freeze_check.py FREEZE_M1_SYNTH.md [--root REPO_ROOT]     (exit 0 only when no slot is PENDING and every file hash matches)
  python3 -I freeze_check.py --self-test
Standard library only. The file holds hashes only; this tool never reads a secret."""
import hashlib, os, re, sys, tempfile

SLOT = re.compile(r"^(SLOT|SEAL) \| ([^|]+) \| ([^|]*)\| (FILLED|PENDING|DERIVED) \| (.*)$")
FILE = re.compile(r"file:(\S+) sha256=([0-9a-f]{64})")


def check(path, root):
    problems, pending, n = [], [], 0
    for line in open(path, encoding="utf-8"):
        m = SLOT.match(line.rstrip("\n"))
        if not m:
            continue
        n += 1
        kind, name, owner, status, value = m.group(1), m.group(2).strip(), m.group(3).strip(), m.group(4), m.group(5)
        if status == "PENDING":
            pending.append(name)
            continue
        f = FILE.search(value)
        if f:
            full = os.path.join(root, f.group(1))
            if not os.path.isfile(full):
                problems.append("%s: file %s missing" % (name, f.group(1)))
            elif hashlib.sha256(open(full, "rb").read()).hexdigest() != f.group(2):
                problems.append("%s: sha256 of %s does not match" % (name, f.group(1)))
        elif kind == "SLOT" and not re.search(r"\b[0-9a-f]{64}\b", value):
            problems.append("%s: FILLED/DERIVED without a sha256" % name)
    return n, pending, problems


def main(argv):
    if "--self-test" in argv:
        return self_test()
    root = argv[argv.index("--root") + 1] if "--root" in argv else os.getcwd()
    n, pending, problems = check(argv[1], root)
    for p in problems:
        print("PROBLEM", p)
    if pending:
        print("%d slots PENDING: %s" % (len(pending), ", ".join(pending)))
    if problems or pending:
        print("freeze check FAILED (%d slots)" % n)
        return 1
    print("freeze check ok (%d slots)" % n)
    return 0


def self_test():
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "a.txt"), "w").write("x")
        h = hashlib.sha256(b"x").hexdigest()
        ok = os.path.join(d, "ok.md")
        open(ok, "w").write("SLOT | a | me | FILLED | file:a.txt sha256=%s\nSEAL | 1 | s | FILLED | anything\n" % h)
        assert check(ok, d) == (2, [], [])
        bad = os.path.join(d, "bad.md")
        open(bad, "w").write("SLOT | a | me | FILLED | file:a.txt sha256=%s\nSLOT | b | me | PENDING | x\nSLOT | c | me | FILLED | no hash\n" % ("0" * 64))
        n, pend, prob = check(bad, d)
        assert n == 3 and pend == ["b"] and len(prob) == 2, (n, pend, prob)
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
