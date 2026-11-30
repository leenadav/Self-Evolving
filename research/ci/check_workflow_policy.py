#!/usr/bin/env python3
"""Check the security policy of every workflow in .github/workflows/ (after protocol-detector@352b00c
tools/check_workflow_policy.py, reduced to the rules this repository needs). Standard library only, no YAML
parser: the rules are line based and the workflows are written to keep them so. Each workflow must:
  - pin every action to a full 40-hex commit SHA (a tag or branch can be moved under us);
  - set a top-level `permissions:` that grants nothing beyond `read` (no `write` anywhere);
  - check out with `persist-credentials: false` (one per actions/checkout);
  - give every job a `timeout-minutes`;
  - not use `pull_request_target` or `secrets.` (CI here needs no secret and runs untrusted pull requests);
  - not hold an unquoted ": " in a one-line `run:` (YAML reads a mapping and the whole workflow fails to load,
    with no job run and no check reported);
  - not expand `${{ github.event.* }}` or `${{ github.head_ref }}` inside a `run:` script (template injection:
    a branch name or title would become shell code); pass them through `env:` instead.
Usage: check_workflow_policy.py [--dir .github/workflows] [--summary FILE] | --self-test
"""
import argparse
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
USES = re.compile(r"^\s*-?\s*uses:\s*(\S+)")
PINNED = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+@[0-9a-f]{40}$")
INJECT = re.compile(r"\$\{\{\s*github\.(event\.|head_ref)")


def check_text(name, text):
    problems = []
    lines = text.splitlines()
    if not re.search(r"^permissions:\s*(\{\}\s*)?$", text, re.M):
        problems.append("%s: no top-level permissions:" % name)
    checkouts = 0
    for n, line in enumerate(lines, 1):
        code = line.split(" #", 1)[0]
        m = USES.match(code)
        if m:
            ref = m.group(1).strip("'\"")
            if not ref.startswith("./") and not ref.startswith("docker://") and not PINNED.match(ref):
                problems.append("%s:%d: action not pinned to a full commit SHA: %s" % (name, n, ref))
            if ref.startswith("actions/checkout@"):
                checkouts += 1
        if re.search(r":\s*write\b", code) or re.search(r"^\s*permissions:\s*write-all", code):
            problems.append("%s:%d: write permission" % (name, n))
        if "pull_request_target" in code:
            problems.append("%s:%d: pull_request_target" % (name, n))
        if "secrets." in code:
            problems.append("%s:%d: uses a secret" % (name, n))
    if len(re.findall(r"^\s*persist-credentials:\s*false\s*$", text, re.M)) < checkouts:
        problems.append("%s: every actions/checkout needs persist-credentials: false" % name)
    # Jobs: the keys two spaces in under `jobs:`; each needs timeout-minutes four spaces in.
    in_jobs, job, timeouts = False, None, {}
    in_run, run_indent = False, 0
    for n, line in enumerate(lines, 1):
        if re.match(r"^jobs:\s*$", line):
            in_jobs = True
            continue
        if in_jobs and re.match(r"^\S", line):
            in_jobs = False
        if in_jobs:
            m = re.match(r"^  ([A-Za-z0-9_-]+):\s*$", line)
            if m:
                job = m.group(1)
                timeouts[job] = False
            elif job and re.match(r"^    timeout-minutes:\s*\d+", line):
                timeouts[job] = True
        stripped = line.lstrip()
        indent = len(line) - len(stripped)
        if in_run and stripped and indent <= run_indent:
            in_run = False
        m = re.match(r"^(\s*)-?\s*run:\s*(.*)$", line)
        if m:
            run_indent = len(m.group(1))
            body = m.group(2)
            in_run = body.strip() in ("|", ">", "|-", ">-")
            if not in_run and body[:1] not in ("'", '"') and ": " in body.split(" #", 1)[0]:
                problems.append("%s:%d: unquoted ': ' in a one-line run: (YAML reads it as a mapping; the workflow "
                                "fails to load)" % (name, n))
            if not in_run and INJECT.search(body):
                problems.append("%s:%d: ${{ github.event / head_ref }} in a run: script" % (name, n))
            continue
        if in_run and INJECT.search(line):
            problems.append("%s:%d: ${{ github.event / head_ref }} in a run: script" % (name, n))
    for j, ok in timeouts.items():
        if not ok:
            problems.append("%s: job %s has no timeout-minutes" % (name, j))
    if not timeouts:
        problems.append("%s: no jobs found" % name)
    return problems


def check_dir(d):
    files = sorted(list(d.glob("*.yml")) + list(d.glob("*.yaml")))
    problems = []
    for f in files:
        problems += check_text(f.name, f.read_text(encoding="utf-8"))
    return files, problems


GOOD = """name: t
on: [pull_request]
permissions:
  contents: read
jobs:
  a:
    runs-on: ubuntu-24.04
    timeout-minutes: 5
    env:
      TITLE: ${{ github.event.pull_request.title }}
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - run: |
          echo "$TITLE"
      - uses: ./local-action
"""


def self_test():
    assert check_text("good", GOOD) == [], check_text("good", GOOD)
    cases = {
        "unpinned": (GOOD.replace("@3d3c42e5aac5ba805825da76410c181273ba90b1", "@v7"), "not pinned"),
        "no perms": (GOOD.replace("permissions:\n  contents: read\n", ""), "no top-level permissions"),
        "write": (GOOD.replace("contents: read", "contents: write"), "write permission"),
        "creds": (GOOD.replace("          persist-credentials: false\n", "          fetch-depth: 0\n"), "persist-credentials"),
        "timeout": (GOOD.replace("    timeout-minutes: 5\n", ""), "no timeout-minutes"),
        "target": (GOOD.replace("on: [pull_request]", "on: [pull_request_target]"), "pull_request_target"),
        "secret": (GOOD.replace("echo \"$TITLE\"", "echo ${{ secrets.X }}"), "uses a secret"),
        "inject": (GOOD.replace("echo \"$TITLE\"", "echo \"${{ github.event.pull_request.title }}\""), "in a run: script"),
        "yaml": (GOOD.replace("      - run: |\n          echo \"$TITLE\"", "      - run: pip install --only-binary :all: x"), "unquoted"),
        "inject1": (GOOD.replace("      - run: |\n          echo \"$TITLE\"", "      - run: echo ${{ github.head_ref }}"), "in a run: script"),
    }
    for label, (text, want) in cases.items():
        got = check_text(label, text)
        assert len(got) == 1 and want in got[0], (label, got)
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "a.yml").write_text(GOOD)
        files, problems = check_dir(Path(td))
        assert len(files) == 1 and problems == []
    print("check_workflow_policy self-test: ok")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--dir", default=str(ROOT / ".github" / "workflows"))
    ap.add_argument("--summary")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    files, problems = check_dir(Path(a.dir))
    for p in problems:
        print("workflow policy: " + p)
    verdict = "ok" if files and not problems else "%d problems" % len(problems)
    print("workflow policy: %s (%d workflow files)" % (verdict, len(files)))
    if a.summary:
        with open(a.summary, "a", encoding="utf-8") as f:
            f.write("Workflow policy: %s (%d files)\n\n" % (verdict, len(files)))
    return 0 if files and not problems else 1


if __name__ == "__main__":
    sys.exit(main())
