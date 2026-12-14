#!/usr/bin/env python3
"""RECORDS-SUMS: every SHA256SUMS under research/edv0/triage_records still matches its directory.

For each directory that holds a SHA256SUMS file, recompute the sha256 of every listed file and report:
  - "sha256 differs"  a listed file whose content changed;
  - "listed file missing";
  - "unlisted file"   a file in that directory (or a subdirectory without its own SHA256SUMS) that the
                      list does not name. SHA256SUMS itself and README / README.md are allowed.
A subdirectory with its own SHA256SUMS is checked on its own and skipped by its parent.
Any problem fails (exit 1). Stdlib only; records are read, never written.

RECORDS-INDEX (same tool): the README.md table (Step | File | What it records) and the directory tree agree:
  - every row has a Step value;
  - every row's File entries resolve: "dir/ (...)" names an existing directory (the parenthesised list is
    descriptive and not checked); otherwise each comma-separated item is a path or glob that matches at
    least one file, a bare name being looked up at the top and then in the step directories;
  - every records subdirectory (dot directories skipped) holds a file some row resolves to, or is named by
    a row as "dir/".
Limit: the table has no result-label column, so no result label is checked; rows are per file group, so a
directory may have more than one row ("at least one", not "exactly one").
"""
import argparse
import glob
import hashlib
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
RECORDS = os.path.normpath(os.path.join(HERE, "..", "triage_records"))
SUMS = "SHA256SUMS"
ALLOWED = {SUMS, "README", "README.md"}
LINE = re.compile(r"^([0-9a-fA-F]{64}) [ *](.+)$")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_sums(path):
    """Return ({relpath: sha}, [bad lines]) from a sha256sum-style list (" " or "*" before the path)."""
    listed, bad = {}, []
    with open(path, encoding="utf-8") as f:
        for n, raw in enumerate(f, 1):
            line = raw.rstrip("\n")
            if not line.strip():
                continue
            m = LINE.match(line)
            if not m:
                bad.append(n)
                continue
            listed[os.path.normpath(m.group(2))] = m.group(1).lower()
    return listed, bad


def sums_dirs(root):
    out = []
    for d, subdirs, files in os.walk(root):
        subdirs.sort()
        if SUMS in files:
            out.append(d)
    return sorted(out)


def files_under(d):
    """Relative paths of files under d, not descending into subdirectories that have their own SHA256SUMS."""
    out = []
    for cur, subdirs, files in os.walk(d):
        subdirs[:] = sorted(s for s in subdirs if not os.path.isfile(os.path.join(cur, s, SUMS)))
        for f in files:
            out.append(os.path.relpath(os.path.join(cur, f), d))
    return sorted(out)


def check_dir(d):
    """Return a list of (relpath, problem) for one directory."""
    listed, bad = parse_sums(os.path.join(d, SUMS))
    problems = [(SUMS, "unparsable line %d" % n) for n in bad]
    for rel in sorted(listed):
        p = os.path.join(d, rel)
        if not os.path.isfile(p):
            problems.append((rel, "listed file missing"))
        elif sha256(p) != listed[rel]:
            problems.append((rel, "sha256 differs"))
    for rel in files_under(d):
        if rel not in listed and os.path.basename(rel) not in ALLOWED:
            problems.append((rel, "unlisted file"))
    return problems


def check(root=RECORDS):
    """Return [(dir relative to root, n listed, problems)] for every directory with a SHA256SUMS."""
    out = []
    for d in sums_dirs(root):
        listed, _ = parse_sums(os.path.join(d, SUMS))
        out.append((os.path.relpath(d, root), len(listed), check_dir(d)))
    return out


def report(results, out=sys.stdout):
    n_bad = 0
    for rel, n, problems in results:
        out.write("%s: %d listed, %d problems\n" % (rel, n, len(problems)))
        for path, why in problems:
            out.write("  FAIL %s/%s: %s\n" % (rel, path, why))
        n_bad += len(problems)
    out.write("records sums: %d directories, %d problems\n" % (len(results), n_bad))
    return 1 if n_bad else 0


README = "README.md"
STEP_DIRS = ("step8", "step9", "step10")
DIR_ENTRY = re.compile(r"^([A-Za-z0-9_./-]+)/\s*(\(.*\))?$")


def parse_readme(path):
    """Return [(line number, step, file cell)] for the rows of the first Step | File table."""
    rows, in_table = [], False
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.lstrip().startswith("|") else None
            if cells is None:
                if in_table:
                    break
                continue
            if not in_table:
                in_table = len(cells) >= 2 and cells[0] == "Step" and cells[1] == "File"
                continue
            if set("".join(cells)) <= set("-: "):
                continue
            rows.append((n, cells[0], cells[1] if len(cells) > 1 else ""))
    return rows


def _resolve(root, item):
    """Files (relative to root) an item of a File cell matches; a bare name is also looked up in step dirs."""
    bases = [""] if "/" in item else [""] + list(STEP_DIRS)
    for b in bases:
        hits = sorted(os.path.relpath(h, root) for h in glob.glob(os.path.join(root, b, item)) if os.path.isfile(h))
        if hits:
            return hits
    return []


def subdirs(root):
    out = []
    for cur, dirs, _ in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        out += [os.path.relpath(os.path.join(cur, d), root) for d in dirs]
    return sorted(out)


def check_index(root=RECORDS):
    """Return [(where, problem)]: rows without a step, dangling rows, subdirectories no row covers."""
    problems, covered = [], set()
    rows = parse_readme(os.path.join(root, README))
    if not rows:
        return [(README, "no Step | File table found")]
    for n, step, cell in rows:
        where = "%s:%d" % (README, n)
        if not step:
            problems.append((where, "row has no step"))
        m = DIR_ENTRY.match(cell)
        if m:
            d = os.path.normpath(m.group(1))
            if os.path.isdir(os.path.join(root, d)):
                covered.add(d)
            else:
                problems.append((where, "dangling row: directory %s/ does not exist" % d))
            continue
        items = [i.strip() for i in cell.split(",") if i.strip()]
        if not items:
            problems.append((where, "row has no file"))
        for item in items:
            hits = _resolve(root, item)
            if not hits:
                problems.append((where, "dangling row: %s matches no file" % item))
            covered.update(os.path.dirname(h) for h in hits)
    for d in subdirs(root):
        if d not in covered:
            problems.append((d + "/", "missing row: no README row covers this directory"))
    return problems


def report_index(problems, out=sys.stdout):
    for where, why in problems:
        out.write("  FAIL %s: %s\n" % (where, why))
    out.write("records index: %d problems (result labels not checked: the table has no label column)\n"
              % len(problems))
    return 1 if problems else 0


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def self_test():
    tmp = tempfile.mkdtemp()
    try:
        good = os.path.join(tmp, "good")
        _write(os.path.join(good, "a.txt"), "alpha\n")
        _write(os.path.join(good, "sub", "b.txt"), "beta\n")
        _write(os.path.join(good, "README.md"), "allowed\n")
        _write(os.path.join(good, SUMS), "%s  a.txt\n%s *sub/b.txt\n" % (
            sha256(os.path.join(good, "a.txt")), sha256(os.path.join(good, "sub", "b.txt"))))
        nested = os.path.join(good, "nested")   # own SUMS: checked alone, skipped by parent
        _write(os.path.join(nested, "c.txt"), "gamma\n")
        _write(os.path.join(nested, SUMS), "%s  c.txt\n" % sha256(os.path.join(nested, "c.txt")))
        res = check(tmp)
        assert [(r, n, p) for r, n, p in res] == [("good", 2, []), ("good/nested", 1, [])], res
        assert report(res, open(os.devnull, "w")) == 0

        bad = os.path.join(tmp, "bad")
        shutil.copytree(good, bad)
        _write(os.path.join(bad, "a.txt"), "tampered\n")
        os.remove(os.path.join(bad, "sub", "b.txt"))
        _write(os.path.join(bad, "extra.json"), "{}\n")
        _write(os.path.join(bad, "nested", "c.txt"), "gamma2\n")
        with open(os.path.join(bad, SUMS), "a") as f:
            f.write("not a sums line\n")
        got = {r: p for r, _, p in check(tmp)}
        assert got["good"] == [] and got["good/nested"] == [], got
        assert sorted(got["bad"]) == sorted([
            (SUMS, "unparsable line 3"), ("a.txt", "sha256 differs"),
            (os.path.join("sub", "b.txt"), "listed file missing"), ("extra.json", "unlisted file")]), got["bad"]
        assert got["bad/nested"] == [("c.txt", "sha256 differs")], got["bad/nested"]
        assert report(check(tmp), open(os.devnull, "w")) == 1
    finally:
        shutil.rmtree(tmp)
    _self_test_index()
    print("self-test ok")


def _self_test_index():
    tmp = tempfile.mkdtemp()
    try:
        table = ("# t\n\n| Step | File | What it records |\n|---|---|---|\n"
                 "| 8 | A.md | bare name found in step8 |\n"
                 "| 10 | B*.md, top.md | glob and a top-level file |\n"
                 "| 11 | runs/ (anything, not checked) | directory row |\n"
                 "| BS1 | bs/C.md | path row |\n\nafter\n")
        _write(os.path.join(tmp, README), table)
        for rel in ("step8/A.md", "step10/B1.md", "top.md", "runs/x.json", "bs/C.md"):
            _write(os.path.join(tmp, rel), "x\n")
        os.makedirs(os.path.join(tmp, ".cache"))   # dot directories are skipped
        assert len(parse_readme(os.path.join(tmp, README))) == 4
        assert check_index(tmp) == [], check_index(tmp)
        assert report_index([], open(os.devnull, "w")) == 0

        os.makedirs(os.path.join(tmp, "orphan"))   # missing row
        _write(os.path.join(tmp, "orphan", "o.md"), "x\n")
        txt = table.replace("| BS1 | bs/C.md | path row |\n",
                            "| BS1 | bs/C.md | path row |\n| 12 | gone/ (x) | dangling dir |\n"
                            "|  | nothere.md | dangling file, no step |\n")
        _write(os.path.join(tmp, README), txt)
        got = check_index(tmp)
        assert got == [
            ("%s:9" % README, "dangling row: directory gone/ does not exist"),
            ("%s:10" % README, "row has no step"),
            ("%s:10" % README, "dangling row: nothere.md matches no file"),
            ("orphan/", "missing row: no README row covers this directory")], got
        assert report_index(got, open(os.devnull, "w")) == 1
    finally:
        shutil.rmtree(tmp)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=RECORDS)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    rc_sums = report(check(a.root))
    rc_index = report_index(check_index(a.root))
    return rc_sums or rc_index


if __name__ == "__main__":
    sys.exit(main())
