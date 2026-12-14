#!/usr/bin/env python3
"""COUNTED-READINESS (report only): which counted-use preconditions have a committed record, per widening rule.

Reads only files tracked in this git repository (no project folder, nothing sealed or hidden). Not a gate and not
wired into any run path. Each cell is FOUND (path + sha256 prefix of the first matching file) or MISSING. A FOUND
cell says only that a committed file matches the stated text rule below; it is not a check that the record is
correct, and no combination of cells means "ready".

Rules (rule codes none, W1, W2-10, W2-30, W2-60, W3; the rule's code is RULE_CODE). A file "names the rule" when it
contains "loc_widen" and the rule token: "W1", "W2-10", ... as a whole token, or for none `loc_widen` followed by
"none" within 3 characters.
  P1 freeze     file name contains FREEZE; it names localize.py and the rule; its last commit is not older than the
                last commit of every RULE_CODE file.
  P2 arms       file name contains ARMS and PARITY; it names the rule and contains both "supplied" and "withheld".
  P3 gate trace file name contains TRACE; it names the rule and contains "isolated".
  P4 prereg     file name contains PREREG; it names the rule and has a line with "Lee" and one of approved / signed.
  P5 closure    file name contains CLOSURE; it names the rule, contains "CF" and "recompute", and names a 40-hex sha.
Searched: tracked text files (.md .json .txt .sha256) under research/, except this tool, its tests and any
tests/ directory. Limit: a record kept only in the project folder, or worded differently, shows as MISSING.
"""
import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
RULES = ("none", "W1", "W2-10", "W2-30", "W2-60", "W3")
RULE_CODE = ("research/evo/edv0/run/localize.py", "research/evo/edv0/run/edv0.py")
EXTS = (".md", ".json", ".txt", ".sha256")
SELF = ("research/edv0/tools/counted_readiness.py", "research/edv0/tools/tests/test_counted_readiness.py")
PRECONDITIONS = (
    ("P1", "freeze newer than the rule's code"),
    ("P2", "arms parity, supplied and withheld"),
    ("P3", "isolated-gate trace"),
    ("P4", "Lee-signed prereg"),
    ("P5", "CF closure recompute on the final head"),
)
HEX40 = re.compile(r"(?<![0-9a-f])[0-9a-f]{40}(?![0-9a-f])")
SIGNED = re.compile(r"^.*\bLee\b.*\b(approved|signed)\b.*$|^.*\b(approved|signed)\b.*\bLee\b.*$", re.I | re.M)


def git(repo, *args):
    return subprocess.run(("git", "-C", repo) + args, check=True, capture_output=True, text=True).stdout


def tracked(repo):
    out = []
    for p in git(repo, "ls-files", "-z", "research").split("\0"):
        if p and p.endswith(EXTS) and p not in SELF and "/tests/" not in "/" + p:
            out.append(p)
    return sorted(out)


def commit_time(repo, path):
    t = git(repo, "log", "-1", "--format=%ct", "--", path).strip()
    return int(t) if t else None


def names_rule(text, rule):
    if "loc_widen" not in text:
        return False
    if rule == "none":
        return re.search(r"loc_widen.{0,3}none", text) is not None
    return re.search(r"(?<![A-Za-z0-9-])" + re.escape(rule) + r"(?![A-Za-z0-9])", text) is not None


def matches(pid, name, text, rule):
    n = name.upper()
    if not names_rule(text, rule):
        return False
    if pid == "P1":
        return "FREEZE" in n and "localize.py" in text
    if pid == "P2":
        return "ARMS" in n and "PARITY" in n and "supplied" in text and "withheld" in text
    if pid == "P3":
        return "TRACE" in n and "isolated" in text
    if pid == "P4":
        return "PREREG" in n and SIGNED.search(text) is not None
    if pid == "P5":
        return "CLOSURE" in n and "CF" in text and "recompute" in text and HEX40.search(text) is not None
    raise ValueError(pid)


def readiness(repo=REPO):
    """Return {rule: {pid: ("FOUND", path, sha12) | ("MISSING", why)}}."""
    files = []
    for p in tracked(repo):
        with open(os.path.join(repo, p), "rb") as f:
            raw = f.read()
        files.append((p, raw.decode("utf-8", "replace"), hashlib.sha256(raw).hexdigest()[:12]))
    code_times = [commit_time(repo, c) for c in RULE_CODE]
    code_t = max(t for t in code_times if t is not None) if any(t is not None for t in code_times) else None
    out = {}
    for rule in RULES:
        row = {}
        for pid, _ in PRECONDITIONS:
            cell, older = ("MISSING", "no committed file matches"), None
            for p, text, sha in files:
                if not matches(pid, os.path.basename(p), text, rule):
                    continue
                if pid == "P1":
                    t = commit_time(repo, p)
                    if code_t is not None and (t is None or t < code_t):
                        older = p
                        continue
                cell = ("FOUND", p, sha)
                break
            if cell[0] == "MISSING" and older:
                cell = ("MISSING", "only freeze older than the rule's code: %s" % older)
            row[pid] = cell
        out[rule] = row
    return out


def table(res):
    head = "| Rule | " + " | ".join("%s %s" % p for p in PRECONDITIONS) + " |"
    lines = [head, "|" + "---|" * (len(PRECONDITIONS) + 1)]
    for rule in RULES:
        cells = []
        for pid, _ in PRECONDITIONS:
            c = res[rule][pid]
            cells.append("FOUND `%s` %s" % (c[1], c[2]) if c[0] == "FOUND" else "MISSING")
        lines.append("| %s | %s |" % (rule, " | ".join(cells)))
    n = sum(1 for r in res.values() for c in r.values() if c[0] == "FOUND")
    lines.append("")
    lines.append("counted readiness: %d FOUND, %d MISSING of %d cells (report only; FOUND = a committed file matches the "
                 "text rule, not a verified record)" % (n, len(RULES) * len(PRECONDITIONS) - n,
                                                        len(RULES) * len(PRECONDITIONS)))
    return "\n".join(lines) + "\n"


def _w(repo, rel, text):
    p = os.path.join(repo, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(text)


def _commit(repo, msg, when):
    env = dict(os.environ, GIT_AUTHOR_DATE="@%d +0000" % when, GIT_COMMITTER_DATE="@%d +0000" % when,
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    subprocess.run(("git", "-C", repo, "add", "-A"), check=True, env=env)
    subprocess.run(("git", "-C", repo, "commit", "-q", "-m", msg), check=True, env=env)


def self_test():
    repo = tempfile.mkdtemp()
    try:
        subprocess.run(("git", "init", "-q", repo), check=True)
        _w(repo, "research/edv0/run_old/OLD_FREEZE.md", "loc_widen W2-30 localize.py\n")
        _commit(repo, "old freeze", 1000)
        for c in RULE_CODE:
            _w(repo, c, "# rule code\n")
        _commit(repo, "rule code", 2000)
        _w(repo, "research/x/FREEZE_W1.md", "closure: localize.py, loc_widen W1\n")
        _w(repo, "research/x/ARMS_PARITY_W1.md", "loc_widen W1 supplied ok, withheld ok\n")
        _w(repo, "research/x/ARMS_PARITY_W3.md", "loc_widen W3 supplied only\n")   # no withheld: MISSING
        _w(repo, "research/x/GATE_TRACE_none.md", "loc_widen none run, isolated gate\n")
        _w(repo, "research/x/PREREG_W2-60.md", "loc_widen W2-60\nApproved by Lee by card, 1 Jan\n")
        _w(repo, "research/x/PREREG_W2-10.md", "loc_widen W2-10\nLee to approve\n")   # not signed: MISSING
        _w(repo, "research/x/CLOSURE_W2-10.md", "loc_widen W2-10 CF recompute on %s\n" % ("a" * 40))
        _w(repo, "research/x/FREEZE_W10.md", "loc_widen W10 localize.py\n")          # W10 is not W1
        _w(repo, "research/x/tests/FREEZE_W3.md", "loc_widen W3 localize.py\n")       # tests/ skipped
        _w(repo, "research/x/FREEZE_W3.jsonl", "loc_widen W3 localize.py\n")          # extension skipped
        _commit(repo, "records", 3000)
        res = readiness(repo)
        got = {(r, pid): c[0] for r in RULES for pid, c in res[r].items()}
        found = sorted(k for k, v in got.items() if v == "FOUND")
        assert found == [("W1", "P1"), ("W1", "P2"), ("W2-10", "P5"), ("W2-60", "P4"), ("none", "P3")], found
        assert res["W2-30"]["P1"] == ("MISSING", "only freeze older than the rule's code: "
                                                 "research/edv0/run_old/OLD_FREEZE.md"), res["W2-30"]["P1"]
        assert res["W1"]["P1"][1] == "research/x/FREEZE_W1.md" and len(res["W1"]["P1"][2]) == 12
        t = table(res)
        assert "5 FOUND, 25 MISSING of 30 cells" in t and "ready" not in t.replace("readiness", ""), t
    finally:
        shutil.rmtree(repo)
    print("self-test ok")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    sys.stdout.write(table(readiness(a.repo)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
